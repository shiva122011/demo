import httpx
import asyncio
from typing import Dict, Optional, List
from datetime import datetime
from app.core.logging_config import logger
from app.core.config import settings


class DeviceIdentifier:
    """Phase 2: AI Device Identification & Classification Engine"""
    
    def __init__(self):
        self.model_database = {}
        self.classification_cache = {}
    
    async def identify_device(self, ip_address: str, mac_address: str) -> Dict:
        """
        Perform comprehensive device identification
        Returns device model, firmware, vendor, and optimal config strategy
        """
        device_info = {
            "ip_address": ip_address,
            "mac_address": mac_address,
            "vendor": None,
            "model": None,
            "firmware_version": None,
            "serial_number": None,
            "device_type": None,
            "confidence_score": 0.0,
            "recommended_profile": None,
            "identification_methods": []
        }
        
        # Method 1: HTTP/HTTPS Banner Analysis
        http_result = await self._probe_http_banner(ip_address)
        if http_result:
            device_info.update(http_result)
            device_info["identification_methods"].append("HTTP_BANNER")
        
        # Method 2: SNMP Probe (if available)
        snmp_result = await self._probe_snmp(ip_address)
        if snmp_result:
            device_info.update(snmp_result)
            device_info["identification_methods"].append("SNMP")
        
        # Method 3: SSH Banner Analysis
        ssh_result = await self._probe_ssh_banner(ip_address)
        if ssh_result:
            device_info.update(ssh_result)
            device_info["identification_methods"].append("SSH_BANNER")
        
        # Method 4: MAC OUI Lookup (fallback)
        if not device_info["vendor"]:
            device_info["vendor"] = self._lookup_vendor_from_mac(mac_address)
            device_info["identification_methods"].append("MAC_OUI")
        
        # Calculate confidence score
        device_info["confidence_score"] = len(device_info["identification_methods"]) * 0.25
        device_info["confidence_score"] = min(device_info["confidence_score"], 1.0)
        
        # Match against known models
        if device_info["vendor"] and device_info["model"]:
            profile = self._match_configuration_profile(
                device_info["vendor"],
                device_info["model"],
                device_info["firmware_version"]
            )
            device_info["recommended_profile"] = profile
        
        logger.info(f"Device identified: {device_info['vendor']} {device_info['model']} "
                   f"(confidence: {device_info['confidence_score']:.2f})")
        
        return device_info
    
    async def _probe_http_banner(self, ip: str) -> Optional[Dict]:
        """Probe HTTP/HTTPS for device information"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                for protocol in ["http", "https"]:
                    try:
                        response = await client.get(f"{protocol}://{ip}/", follow_redirects=True)
                        headers = response.headers
                        
                        # Extract server information
                        server = headers.get("server", "")
                        www_authenticate = headers.get("www-authenticate", "")
                        
                        result = {}
                        
                        # Common router patterns
                        if "mikrotik" in server.lower():
                            result = {"vendor": "MikroTik", "device_type": "Router"}
                        elif "tp-link" in server.lower():
                            result = {"vendor": "TP-Link", "device_type": "Router"}
                        elif "cisco" in server.lower():
                            result = {"vendor": "Cisco", "device_type": "Router/Switch"}
                        elif "huawei" in server.lower():
                            result = {"vendor": "Huawei", "device_type": "Router"}
                        elif "netgear" in server.lower():
                            result = {"vendor": "Netgear", "device_type": "Router"}
                        elif "ubiquiti" in server.lower() or "unifi" in server.lower():
                            result = {"vendor": "Ubiquiti", "device_type": "Router/Switch"}
                        
                        # Try to extract model from page title or content
                        if "routerboard" in response.text.lower():
                            result["device_type"] = "RouterBoard"
                        
                        if result:
                            return result
                            
                    except Exception:
                        continue
        except Exception as e:
            logger.debug(f"HTTP probe failed for {ip}: {e}")
        
        return None
    
    async def _probe_snmp(self, ip: str) -> Optional[Dict]:
        """Probe SNMP for device information"""
        # Simplified implementation - full implementation would use pysnmp
        try:
            # Common community strings to try
            communities = ["public", "private", "admin"]
            
            for community in communities:
                # In production, actual SNMP queries would be made here
                # OID examples:
                # sysDescr: 1.3.6.1.2.1.1.1.0
                # sysObjectID: 1.3.6.1.2.1.1.2.0
                # sysUpTime: 1.3.6.1.2.1.1.3.0
                pass
            
            return None
        except Exception as e:
            logger.debug(f"SNMP probe failed for {ip}: {e}")
            return None
    
    async def _probe_ssh_banner(self, ip: str) -> Optional[Dict]:
        """Probe SSH banner for device information"""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, 22),
                timeout=3.0
            )
            
            # Read SSH banner
            banner = await asyncio.wait_for(reader.readline(), timeout=2.0)
            banner_str = banner.decode('utf-8', errors='ignore')
            
            writer.close()
            await writer.wait_closed()
            
            result = {}
            
            # Parse SSH banner
            if "mikrotik" in banner_str.lower():
                result = {"vendor": "MikroTik", "device_type": "Router"}
            elif "cisco" in banner_str.lower():
                result = {"vendor": "Cisco", "device_type": "Router/Switch"}
            elif "ubiquiti" in banner_str.lower():
                result = {"vendor": "Ubiquiti", "device_type": "Router"}
            elif "openwrt" in banner_str.lower():
                result = {"vendor": "OpenWrt", "device_type": "Router"}
            
            return result if result else None
            
        except Exception as e:
            logger.debug(f"SSH probe failed for {ip}: {e}")
            return None
    
    def _lookup_vendor_from_mac(self, mac_address: str) -> str:
        """Lookup vendor from MAC OUI"""
        if not mac_address or len(mac_address) < 8:
            return "Unknown"
        
        oui = mac_address[:8].upper().replace(":", "").replace("-", "")
        
        vendor_map = {
            "001A2B": "TP-Link",
            "0026F2": "Cisco",
            "F4F5D8": "Huawei",
            "001E58": "Netgear",
            "001882": "Ubiquiti",
            "0014BF": "MikroTik",
            "000C42": "MikroTik",
            "001B2F": "D-Link",
            "001CF0": "H3C",
        }
        
        return vendor_map.get(oui[:6], "Unknown")
    
    def _match_configuration_profile(self, vendor: str, model: str, 
                                     firmware: Optional[str] = None) -> Optional[Dict]:
        """
        Match device to optimal configuration profile
        Uses AI/ML in production, simplified here
        """
        # This would query the ML model or database of known profiles
        profile_key = f"{vendor}_{model}"
        
        # Check cache first
        if profile_key in self.classification_cache:
            return self.classification_cache[profile_key]
        
        # Generate recommended profile based on device characteristics
        profile = {
            "profile_name": f"{vendor}_{model}_default",
            "vendor": vendor,
            "model": model,
            "config_template": self._get_template_for_device(vendor, model),
            "priority": 1,
            "success_rate": 0.95  # Would be learned from historical data
        }
        
        self.classification_cache[profile_key] = profile
        return profile
    
    def _get_template_for_device(self, vendor: str, model: str) -> Dict:
        """Get configuration template for specific vendor/model"""
        templates = {
            "MikroTik": {
                "connection_method": "netmiko",
                "device_type": "mikrotik_routeros",
                "config_commands": ["system identity", "interface bridge", "ip dhcp-server"]
            },
            "TP-Link": {
                "connection_method": "netmiko",
                "device_type": "tplink_switch",
                "config_commands": ["hostname", "vlan", "interface"]
            },
            "Cisco": {
                "connection_method": "netmiko",
                "device_type": "cisco_ios",
                "config_commands": ["hostname", "interface", "ip routing"]
            },
            "Ubiquiti": {
                "connection_method": "netmiko",
                "device_type": "ubiquiti_edge",
                "config_commands": ["set system hostname", "set interfaces"]
            }
        }
        
        return templates.get(vendor, {
            "connection_method": "netmiko",
            "device_type": "generic",
            "config_commands": []
        })
    
    def learn_from_deployment(self, vendor: str, model: str, 
                             success: bool, config_used: Dict) -> None:
        """
        Phase 9: Learn from deployment outcomes
        Update AI model with successful/unsuccessful configurations
        """
        # In production, this would update the ML model
        logger.info(f"Learning from deployment: {vendor} {model} - {'Success' if success else 'Failed'}")
        
        # Store in learning database
        # Update success rates for configuration profiles
        pass


# Singleton instance
identifier = DeviceIdentifier()
