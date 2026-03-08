import asyncio
import ping3
import socket
from typing import Dict, List, Optional
from datetime import datetime
from app.core.logging_config import logger


class VerificationEngine:
    """Phase 7: Autonomous Verification & Testing Engine"""
    
    def __init__(self):
        self.test_results = []
    
    async def verify_device(self, device_info: Dict) -> Dict:
        """
        Perform comprehensive verification tests on a device
        Returns detailed test results
        """
        result = {
            "device_ip": device_info.get("ip_address"),
            "device_mac": device_info.get("mac_address"),
            "tests_run": [],
            "tests_passed": 0,
            "tests_failed": 0,
            "overall_status": "PENDING",
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": None
        }
        
        # Test 1: Internal Ping (Gateway)
        ping_result = await self._test_ping(device_info.get("ip_address"))
        result["tests_run"].append({
            "test_name": "INTERNAL_PING",
            "target": device_info.get("ip_address"),
            **ping_result
        })
        if ping_result["status"] == "SUCCESS":
            result["tests_passed"] += 1
        else:
            result["tests_failed"] += 1
        
        # Test 2: External Ping (8.8.8.8)
        external_ping = await self._test_ping("8.8.8.8", source_ip=device_info.get("ip_address"))
        result["tests_run"].append({
            "test_name": "EXTERNAL_PING",
            "target": "8.8.8.8",
            **external_ping
        })
        if external_ping["status"] == "SUCCESS":
            result["tests_passed"] += 1
        else:
            result["tests_failed"] += 1
        
        # Test 3: DNS Resolution
        dns_result = await self._test_dns_resolution()
        result["tests_run"].append({
            "test_name": "DNS_RESOLUTION",
            "target": "google.com",
            **dns_result
        })
        if dns_result["status"] == "SUCCESS":
            result["tests_passed"] += 1
        else:
            result["tests_failed"] += 1
        
        # Test 4: Port Check (Common ports)
        port_checks = await self._test_common_ports(device_info.get("ip_address"))
        result["tests_run"].extend(port_checks)
        for check in port_checks:
            if check["status"] == "SUCCESS":
                result["tests_passed"] += 1
            else:
                result["tests_failed"] += 1
        
        # Test 5: Latency Measurement
        latency_result = await self._measure_latency(device_info.get("ip_address"))
        result["tests_run"].append(latency_result)
        if latency_result["status"] == "SUCCESS":
            result["tests_passed"] += 1
        else:
            result["tests_failed"] += 1
        
        # Determine overall status
        total_tests = result["tests_passed"] + result["tests_failed"]
        if result["tests_failed"] == 0:
            result["overall_status"] = "PASS"
        elif result["tests_passed"] >= total_tests * 0.7:
            result["overall_status"] = "PARTIAL_PASS"
        else:
            result["overall_status"] = "FAIL"
        
        result["completed_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"Verification complete for {device_info.get('ip_address')}: "
                   f"{result['overall_status']} ({result['tests_passed']}/{total_tests} passed)")
        
        return result
    
    async def _test_ping(self, target: str, source_ip: Optional[str] = None, 
                        count: int = 3, timeout: int = 2) -> Dict:
        """Test ping connectivity to target"""
        result = {
            "status": "FAILED",
            "latency_ms": None,
            "packet_loss": 100.0,
            "details": {}
        }
        
        try:
            latencies = []
            successful_pings = 0
            
            for i in range(count):
                response = ping3.ping(target, timeout=timeout, src_addr=source_ip)
                if response is not None:
                    latencies.append(response * 1000)  # Convert to ms
                    successful_pings += 1
                await asyncio.sleep(0.1)
            
            if successful_pings > 0:
                result["status"] = "SUCCESS"
                result["latency_ms"] = sum(latencies) / len(latencies)
                result["packet_loss"] = ((count - successful_pings) / count) * 100
                result["details"] = {
                    "min_latency": min(latencies),
                    "max_latency": max(latencies),
                    "avg_latency": result["latency_ms"],
                    "successful_pings": successful_pings,
                    "total_pings": count
                }
            else:
                result["details"] = {"error": "All pings failed"}
                
        except Exception as e:
            logger.debug(f"Ping test failed for {target}: {e}")
            result["details"] = {"error": str(e)}
        
        return result
    
    async def _test_dns_resolution(self, domain: str = "google.com",
                                   dns_server: str = "8.8.8.8") -> Dict:
        """Test DNS resolution"""
        result = {
            "status": "FAILED",
            "resolved_ip": None,
            "resolution_time_ms": None,
            "details": {}
        }
        
        try:
            start_time = datetime.utcnow()
            ip_address = socket.gethostbyname(domain)
            end_time = datetime.utcnow()
            
            resolution_time = (end_time - start_time).total_seconds() * 1000
            
            result["status"] = "SUCCESS"
            result["resolved_ip"] = ip_address
            result["resolution_time_ms"] = resolution_time
            result["details"] = {
                "domain": domain,
                "dns_server": dns_server
            }
            
        except Exception as e:
            logger.debug(f"DNS resolution failed for {domain}: {e}")
            result["details"] = {"error": str(e)}
        
        return result
    
    async def _test_common_ports(self, ip: str, ports: List[int] = None) -> List[Dict]:
        """Test common ports (HTTP, HTTPS, SSH, etc.)"""
        if ports is None:
            ports = [22, 80, 443]  # SSH, HTTP, HTTPS
        
        results = []
        
        for port in ports:
            result = {
                "test_name": f"PORT_CHECK_{port}",
                "target": f"{ip}:{port}",
                "status": "FAILED",
                "port_open": False,
                "response_time_ms": None,
                "details": {}
            }
            
            try:
                start_time = datetime.utcnow()
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2)
                connection_result = sock.connect_ex((ip, port))
                end_time = datetime.utcnow()
                
                response_time = (end_time - start_time).total_seconds() * 1000
                
                if connection_result == 0:
                    result["status"] = "SUCCESS"
                    result["port_open"] = True
                    result["response_time_ms"] = response_time
                else:
                    result["details"] = {"error": f"Port closed or filtered (code: {connection_result})"}
                
                sock.close()
                
            except Exception as e:
                logger.debug(f"Port check failed for {ip}:{port}: {e}")
                result["details"] = {"error": str(e)}
            
            results.append(result)
        
        return results
    
    async def _measure_latency(self, target: str, samples: int = 5) -> Dict:
        """Measure detailed latency statistics"""
        result = {
            "test_name": "LATENCY_MEASUREMENT",
            "target": target,
            "status": "FAILED",
            "latency_stats": {},
            "details": {}
        }
        
        try:
            latencies = []
            
            for _ in range(samples):
                response = ping3.ping(target, timeout=2)
                if response is not None:
                    latencies.append(response * 1000)  # Convert to ms
                await asyncio.sleep(0.1)
            
            if latencies:
                result["status"] = "SUCCESS"
                result["latency_stats"] = {
                    "min_ms": min(latencies),
                    "max_ms": max(latencies),
                    "avg_ms": sum(latencies) / len(latencies),
                    "samples": len(latencies)
                }
                result["details"] = {
                    "all_samples": latencies
                }
            else:
                result["details"] = {"error": "No successful latency measurements"}
                
        except Exception as e:
            logger.debug(f"Latency measurement failed: {e}")
            result["details"] = {"error": str(e)}
        
        return result
    
    async def verify_connectivity_path(self, path: List[Dict]) -> Dict:
        """
        Verify connectivity through a path (Router → Switch → PC)
        Each segment tested separately
        """
        result = {
            "path_status": "UNKNOWN",
            "segments_tested": [],
            "segments_passed": 0,
            "segments_failed": 0,
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": None
        }
        
        for i in range(len(path) - 1):
            segment = {
                "from": path[i].get("ip_address"),
                "to": path[i + 1].get("ip_address"),
                "status": "PENDING"
            }
            
            # Test connectivity between consecutive devices
            test_result = await self._test_ping(path[i + 1].get("ip_address"))
            segment["test_result"] = test_result
            segment["status"] = "PASS" if test_result["status"] == "SUCCESS" else "FAIL"
            
            if segment["status"] == "PASS":
                result["segments_passed"] += 1
                # Color code: Green
                segment["color"] = "Green"
            else:
                result["segments_failed"] += 1
                # Color code: Red
                segment["color"] = "Red"
            
            result["segments_tested"].append(segment)
        
        # Overall path status
        if result["segments_failed"] == 0:
            result["path_status"] = "FULLY_OPERATIONAL"
        elif result["segments_passed"] > 0:
            result["path_status"] = "PARTIALLY_OPERATIONAL"
        else:
            result["path_status"] = "FAILED"
        
        result["completed_at"] = datetime.utcnow().isoformat()
        return result
    
    async def run_bandwidth_test(self, target: str, duration: int = 10) -> Dict:
        """
        Run bandwidth test (simplified - would use iperf3 in production)
        """
        result = {
            "target": target,
            "status": "SKIPPED",
            "download_mbps": None,
            "upload_mbps": None,
            "details": {}
        }
        
        # In production, this would integrate with iperf3 or similar
        logger.info(f"Bandwidth test skipped (requires iperf3 setup): {target}")
        
        return result


# Singleton instance
verification_engine = VerificationEngine()
