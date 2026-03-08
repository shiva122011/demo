from netmiko import ConnectHandler, NetmikoTimeoutException, NetmikoAuthenticationException
from typing import Dict, List, Optional, Any
from datetime import datetime
from app.core.logging_config import logger
from app.core.config import settings


class ConfigurationEngine:
    """Phase 3 & 4: Intelligent Configuration Engine & Multi-Level Auto Configuration"""
    
    def __init__(self):
        self.active_connections = {}
        self.config_history = []
    
    async def configure_device(self, device_info: Dict, config_profile: Dict) -> Dict:
        """
        Apply configuration to a device using the selected profile
        Returns configuration result with status and details
        """
        result = {
            "device_ip": device_info.get("ip_address"),
            "device_mac": device_info.get("mac_address"),
            "vendor": device_info.get("vendor"),
            "model": device_info.get("model"),
            "status": "PENDING",
            "steps_completed": [],
            "steps_failed": [],
            "errors": [],
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": None
        }
        
        try:
            # Establish connection
            connection = await self._establish_connection(device_info)
            if not connection:
                result["status"] = "FAILED"
                result["errors"].append("Failed to establish connection")
                return result
            
            result["steps_completed"].append("CONNECTION_ESTABLISHED")
            
            # Apply base configuration
            base_config_result = await self._apply_base_config(connection, config_profile)
            if base_config_result["success"]:
                result["steps_completed"].append("BASE_CONFIG_APPLIED")
                result.update(base_config_result.get("config_values", {}))
            else:
                result["steps_failed"].append("BASE_CONFIG")
                result["errors"].extend(base_config_result.get("errors", []))
            
            # Apply firewall rules
            if "firewall_rules" in config_profile:
                fw_result = await self._apply_firewall_rules(connection, config_profile["firewall_rules"])
                if fw_result["success"]:
                    result["steps_completed"].append("FIREWALL_RULES_APPLIED")
                else:
                    result["steps_failed"].append("FIREWALL_RULES")
            
            # Apply NAT rules
            if "nat_rules" in config_profile:
                nat_result = await self._apply_nat_rules(connection, config_profile["nat_rules"])
                if nat_result["success"]:
                    result["steps_completed"].append("NAT_RULES_APPLIED")
                else:
                    result["steps_failed"].append("NAT_RULES")
            
            # Apply VLAN configuration
            if "vlan_config" in config_profile:
                vlan_result = await self._apply_vlan_config(connection, config_profile["vlan_config"])
                if vlan_result["success"]:
                    result["steps_completed"].append("VLAN_CONFIGURED")
                else:
                    result["steps_failed"].append("VLAN_CONFIG")
            
            # Save configuration
            save_result = await self._save_configuration(connection)
            if save_result["success"]:
                result["steps_completed"].append("CONFIG_SAVED")
            else:
                result["steps_failed"].append("CONFIG_SAVE")
            
            # Close connection
            await self._close_connection(connection)
            result["steps_completed"].append("CONNECTION_CLOSED")
            
            # Determine final status
            if not result["steps_failed"]:
                result["status"] = "SUCCESS"
            elif len(result["steps_completed"]) > len(result["steps_failed"]):
                result["status"] = "PARTIAL_SUCCESS"
            else:
                result["status"] = "FAILED"
            
        except Exception as e:
            logger.error(f"Configuration error: {e}")
            result["status"] = "FAILED"
            result["errors"].append(str(e))
        
        result["completed_at"] = datetime.utcnow().isoformat()
        return result
    
    async def _establish_connection(self, device_info: Dict) -> Optional[Any]:
        """Establish SSH/Telnet connection to device"""
        try:
            connection_params = {
                'host': device_info['ip_address'],
                'username': settings.DEFAULT_USERNAME,
                'password': settings.DEFAULT_PASSWORD,
                'device_type': device_info.get('device_type', 'generic'),
                'timeout': 30,
                'session_timeout': 60
            }
            
            # Add vendor-specific parameters
            vendor = device_info.get('vendor', '').lower()
            if 'mikrotik' in vendor:
                connection_params['device_type'] = 'mikrotik_routeros'
            elif 'cisco' in vendor:
                connection_params['device_type'] = 'cisco_ios'
            elif 'ubiquiti' in vendor:
                connection_params['device_type'] = 'ubiquiti_edge'
            elif 'tp-link' in vendor or 'tplink' in vendor:
                connection_params['device_type'] = 'tplink_switch'
            
            logger.info(f"Connecting to {device_info['ip_address']}...")
            
            # In production, this would be async
            connection = ConnectHandler(**connection_params)
            self.active_connections[device_info['ip_address']] = connection
            
            logger.info(f"Connected to {device_info['ip_address']}")
            return connection
            
        except NetmikoAuthenticationException as e:
            logger.error(f"Authentication failed for {device_info['ip_address']}: {e}")
            return None
        except NetmikoTimeoutException as e:
            logger.error(f"Connection timeout for {device_info['ip_address']}: {e}")
            return None
        except Exception as e:
            logger.error(f"Connection error for {device_info['ip_address']}: {e}")
            return None
    
    async def _apply_base_config(self, connection: Any, profile: Dict) -> Dict:
        """Apply base configuration (WAN, LAN, DHCP, DNS)"""
        result = {"success": False, "config_values": {}, "errors": []}
        
        try:
            commands = []
            config_values = {}
            
            # WAN Configuration
            wan_type = profile.get('wan_type', 'DHCP')
            if wan_type == 'PPPoE':
                commands.extend([
                    f"/interface pppoe-client add name=pppoe-out1 interface=ether1 user={profile.get('pppoe_user')} password={profile.get('pppoe_password')}",
                    "/ip dhcp-client add disabled=no interface=pppoe-out1"
                ])
                config_values['wan_type'] = 'PPPoE'
            elif wan_type == 'STATIC':
                commands.extend([
                    f"/ip address add address={profile.get('wan_ip')}/24 interface=ether1",
                    f"/ip route add gateway={profile.get('gateway')}"
                ])
                config_values['wan_type'] = 'STATIC'
                config_values['wan_ip'] = profile.get('wan_ip')
            else:  # DHCP
                commands.append("/ip dhcp-client add disabled=no interface=ether1")
                config_values['wan_type'] = 'DHCP'
            
            # LAN Configuration
            lan_ip = profile.get('lan_ip', '192.168.88.1')
            commands.extend([
                f"/ip address add address={lan_ip}/24 interface=bridge",
                "/interface bridge add name=bridge"
            ])
            config_values['lan_ip'] = lan_ip
            
            # DHCP Server Configuration
            if profile.get('enable_dhcp', True):
                dhcp_start = profile.get('dhcp_pool_start', '192.168.88.10')
                dhcp_end = profile.get('dhcp_pool_end', '192.168.88.254')
                commands.extend([
                    "/ip pool add name=dhcp_pool ranges={dhcp_start}-{dhcp_end}".format(
                        dhcp_start=dhcp_start, dhcp_end=dhcp_end),
                    "/ip dhcp-server add name=dhcp1 interface=bridge address-pool=dhcp_pool disabled=no",
                    "/ip dhcp-server network add address=192.168.88.0/24 gateway={lan_ip} dns-servers={dns}".format(
                        lan_ip=lan_ip, dns=profile.get('dns_primary', '8.8.8.8'))
                ])
                config_values['dhcp_enabled'] = True
                config_values['dhcp_pool_start'] = dhcp_start
                config_values['dhcp_pool_end'] = dhcp_end
            
            # DNS Configuration
            dns_primary = profile.get('dns_primary', '8.8.8.8')
            dns_secondary = profile.get('dns_secondary', '8.8.4.4')
            commands.append(f"/ip dns set servers={dns_primary},{dns_secondary}")
            config_values['dns_primary'] = dns_primary
            config_values['dns_secondary'] = dns_secondary
            
            # Execute commands
            for cmd in commands:
                try:
                    output = connection.send_command(cmd)
                    logger.debug(f"Command executed: {cmd[:50]}...")
                except Exception as e:
                    logger.warning(f"Command failed: {cmd} - {e}")
                    result["errors"].append(f"Command failed: {cmd}")
            
            result["success"] = True
            result["config_values"] = config_values
            
        except Exception as e:
            logger.error(f"Base config error: {e}")
            result["errors"].append(str(e))
        
        return result
    
    async def _apply_firewall_rules(self, connection: Any, rules: Dict) -> Dict:
        """Apply firewall rules"""
        result = {"success": True, "errors": []}
        
        try:
            # Default secure firewall rules
            default_rules = [
                "/ip firewall filter add chain=input connection-state=established,related action=accept",
                "/ip firewall filter add chain=input connection-state=invalid action=drop",
                "/ip firewall filter add chain=input protocol=icmp action=accept",
                "/ip firewall filter add chain=input dst-port=22 protocol=tcp action=accept",
                "/ip firewall filter add chain=input action=drop"
            ]
            
            for rule in default_rules:
                try:
                    connection.send_command(rule)
                except Exception as e:
                    logger.warning(f"Firewall rule failed: {e}")
            
        except Exception as e:
            logger.error(f"Firewall config error: {e}")
            result["success"] = False
            result["errors"].append(str(e))
        
        return result
    
    async def _apply_nat_rules(self, connection: Any, rules: Dict) -> Dict:
        """Apply NAT rules"""
        result = {"success": True, "errors": []}
        
        try:
            # Enable masquerade NAT
            nat_cmd = "/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade"
            connection.send_command(nat_cmd)
            
        except Exception as e:
            logger.error(f"NAT config error: {e}")
            result["success"] = False
            result["errors"].append(str(e))
        
        return result
    
    async def _apply_vlan_config(self, connection: Any, vlan_config: Dict) -> Dict:
        """Apply VLAN configuration"""
        result = {"success": True, "errors": []}
        
        try:
            vlans = vlan_config.get('vlans', [])
            for vlan in vlans:
                vlan_id = vlan.get('id')
                vlan_name = vlan.get('name', f'VLAN{vlan_id}')
                
                # Create VLAN interface
                cmd = f"/interface vlan add name={vlan_name} vlan-id={vlan_id} interface=bridge"
                connection.send_command(cmd)
            
        except Exception as e:
            logger.error(f"VLAN config error: {e}")
            result["success"] = False
            result["errors"].append(str(e))
        
        return result
    
    async def _save_configuration(self, connection: Any) -> Dict:
        """Save configuration to persistent storage"""
        result = {"success": False, "errors": []}
        
        try:
            # Vendor-specific save commands
            device_type = getattr(connection, 'device_type', '')
            
            if 'mikrotik' in device_type:
                connection.send_command('/system backup save name=auto_backup')
            elif 'cisco' in device_type:
                connection.send_command('write memory')
            elif 'ubiquiti' in device_type:
                connection.send_command('save')
            else:
                connection.send_command('write memory')
            
            result["success"] = True
            logger.info("Configuration saved successfully")
            
        except Exception as e:
            logger.error(f"Save config error: {e}")
            result["errors"].append(str(e))
        
        return result
    
    async def _close_connection(self, connection: Any) -> None:
        """Close device connection"""
        try:
            if connection:
                connection.disconnect()
                logger.info("Connection closed")
        except Exception as e:
            logger.error(f"Error closing connection: {e}")
    
    async def configure_hierarchy(self, devices: List[Dict], hierarchy: Dict) -> Dict:
        """
        Phase 4: Multi-Level Auto Configuration
        Configure Router → Switches → End Devices in order
        """
        result = {
            "hierarchy_status": "IN_PROGRESS",
            "levels_completed": [],
            "devices_configured": [],
            "devices_failed": [],
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": None
        }
        
        # Level 1: Configure Router(s)
        logger.info("=== LEVEL 1: Configuring Routers ===")
        routers = [d for d in devices if d.get('device_type') == 'Router']
        router_results = await self._configure_level(routers, "ROUTER")
        
        result["levels_completed"].append({
            "level": 1,
            "type": "ROUTER",
            "results": router_results
        })
        
        # Check if router configuration succeeded before proceeding
        if any(r['status'] == 'FAILED' for r in router_results):
            result["hierarchy_status"] = "FAILED_AT_ROUTER"
            result["devices_failed"].extend([r for r in router_results if r['status'] == 'FAILED'])
            return result
        
        result["devices_configured"].extend(router_results)
        
        # Level 2: Configure Switches
        logger.info("=== LEVEL 2: Configuring Switches ===")
        switches = [d for d in devices if d.get('device_type') == 'Switch']
        switch_results = await self._configure_level(switches, "SWITCH")
        
        result["levels_completed"].append({
            "level": 2,
            "type": "SWITCH",
            "results": switch_results
        })
        result["devices_configured"].extend(switch_results)
        
        # Level 3: Configure End Devices
        logger.info("=== LEVEL 3: Validating End Devices ===")
        end_devices = [d for d in devices if d.get('device_type') == 'End Device']
        end_results = await self._configure_level(end_devices, "END_DEVICE")
        
        result["levels_completed"].append({
            "level": 3,
            "type": "END_DEVICE",
            "results": end_results
        })
        result["devices_configured"].extend(end_results)
        
        # Final status
        failed_count = sum(1 for d in result["devices_configured"] if d.get('status') == 'FAILED')
        if failed_count == 0:
            result["hierarchy_status"] = "COMPLETED"
        elif failed_count < len(result["devices_configured"]) / 2:
            result["hierarchy_status"] = "PARTIAL_SUCCESS"
        else:
            result["hierarchy_status"] = "FAILED"
        
        result["completed_at"] = datetime.utcnow().isoformat()
        return result
    
    async def _configure_level(self, devices: List[Dict], level_type: str) -> List[Dict]:
        """Configure all devices at a specific hierarchy level"""
        results = []
        
        for device in devices:
            profile = device.get('config_profile', {})
            result = await self.configure_device(device, profile)
            result['level'] = level_type
            results.append(result)
        
        return results


# Singleton instance
config_engine = ConfigurationEngine()
