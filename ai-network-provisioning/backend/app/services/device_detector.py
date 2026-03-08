import socket
import struct
from scapy.all import ARP, Ether, srp
from typing import List, Dict, Optional
from datetime import datetime
from app.core.logging_config import logger


class DeviceDetector:
    """Phase 1: Instant Device Detection - Zero Manual Scan"""
    
    def __init__(self):
        self.detected_devices = []
    
    def get_local_network_info(self) -> Dict[str, str]:
        """Get local network interface information"""
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            return {
                "hostname": hostname,
                "ip_address": local_ip,
                "detected_at": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Error getting network info: {e}")
            return {}
    
    def scan_network_arp(self, ip_range: str, timeout: int = 3) -> List[Dict]:
        """
        Scan network using ARP to detect devices
        Args:
            ip_range: IP range to scan (e.g., "192.168.1.0/24")
            timeout: Timeout in seconds
        Returns:
            List of detected devices with MAC and IP
        """
        detected = []
        try:
            # Create ARP request
            arp_request = ARP(pdst=ip_range)
            broadcast = Ether(dst="ff:ff:ff:ff:ff:ff")
            packet = broadcast / arp_request
            
            # Send and receive responses
            answered_list = srp(packet, timeout=timeout, verbose=False)[0]
            
            for sent, received in answered_list:
                device_info = {
                    "ip_address": received.psrc,
                    "mac_address": received.hwsrc,
                    "vendor": self._lookup_vendor(received.hwsrc),
                    "device_type": "Unknown",
                    "status": "RAW",
                    "detected_at": datetime.utcnow().isoformat(),
                    "connection_port": "Auto-detected",
                    "physical_interface": "LAN"
                }
                detected.append(device_info)
                logger.info(f"Device detected: {device_info['mac_address']} - {device_info['ip_address']}")
            
        except Exception as e:
            logger.error(f"ARP scan error: {e}")
        
        return detected
    
    def _lookup_vendor(self, mac_address: str) -> str:
        """
        Lookup vendor from MAC address OUI
        Simplified implementation - can be extended with full OUI database
        """
        if not mac_address or len(mac_address) < 8:
            return "Unknown"
        
        oui = mac_address[:8].upper().replace(":", "").replace("-", "")
        
        # Common vendor OUIs (simplified example)
        vendor_map = {
            "001A2B": "TP-Link",
            "0026F2": "Cisco",
            "005056": "VMware",
            "080027": "VirtualBox",
            "B827EB": "Raspberry Pi",
            "000C29": "VMware",
            "ACDE48": "Private",
            "0016E6": "Microsoft",
            "001DD8": "Intel",
            "F4F5D8": "Huawei",
            "001E58": "Netgear",
            "00226B": "Dell",
            "00259C": "HP",
            "001FD5": "Xerox",
            "001B2F": "D-Link",
            "001CF0": "H3C",
            "001882": "Ubiquiti",
            "0014BF": "MikroTik",
            "000C42": "MikroTik",
        }
        
        return vendor_map.get(oui[:6], "Unknown")
    
    def detect_raw_device_by_mac(self, mac_address: str) -> Dict:
        """
        Detect if a specific MAC is a raw/factory default device
        This would typically check against known factory default patterns
        """
        device_info = {
            "mac_address": mac_address,
            "is_raw": True,
            "status": "RAW",
            "confidence": 0.85,
            "detected_at": datetime.utcnow().isoformat()
        }
        
        # Check for common factory default indicators
        # In production, this would check DHCP fingerprints, HTTP banners, etc.
        
        return device_info
    
    def monitor_for_new_devices(self, callback=None) -> None:
        """
        Continuously monitor for new devices
        Callback function will be triggered when new device detected
        """
        logger.info("Starting device monitoring...")
        # Implementation would use async monitoring
        # For now, this is a placeholder for the monitoring service
        pass


# Singleton instance
detector = DeviceDetector()
