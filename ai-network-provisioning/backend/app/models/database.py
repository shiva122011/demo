from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Float, ForeignKey, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

Base = declarative_base()


class Device(Base):
    """Device table - stores all network devices"""
    __tablename__ = "devices"
    
    id = Column(Integer, primary_key=True, index=True)
    mac_address = Column(String(17), unique=True, index=True, nullable=False)
    vendor = Column(String(100))
    model = Column(String(200))
    firmware_version = Column(String(50))
    serial_number = Column(String(100))
    device_type = Column(String(50))  # Router, Switch, End Device
    ip_address = Column(String(15))
    status = Column(String(20))  # RAW, UNCONFIGURED, CONFIGURING, CONFIGURED, ERROR
    connection_port = Column(String(50))
    physical_interface = Column(String(50))
    discovered_at = Column(DateTime, default=datetime.utcnow)
    configured_at = Column(DateTime)
    last_seen = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    configurations = relationship("Configuration", back_populates="device")
    test_results = relationship("TestResult", back_populates="device")
    errors = relationship("ErrorLog", back_populates="device")


class Configuration(Base):
    """Configuration table - stores device configurations"""
    __tablename__ = "configurations"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
    config_type = Column(String(50))  # Base, Rules, Policy
    wan_type = Column(String(20))  # PPPoE, Static, DHCP
    wan_ip = Column(String(15))
    lan_ip = Column(String(15))
    subnet_mask = Column(String(15))
    dhcp_pool_start = Column(String(15))
    dhcp_pool_end = Column(String(15))
    dns_primary = Column(String(15))
    dns_secondary = Column(String(15))
    vlan_config = Column(JSON)
    firewall_rules = Column(JSON)
    nat_rules = Column(JSON)
    acl_policies = Column(JSON)
    config_template = Column(Text)
    applied_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    device = relationship("Device", back_populates="configurations")


class TestResult(Base):
    """Test results table - stores verification results"""
    __tablename__ = "test_results"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
    test_type = Column(String(50))  # Ping, DNS, Bandwidth, Port
    test_target = Column(String(100))
    status = Column(String(20))  # Success, Failed, Timeout
    latency_ms = Column(Float)
    packet_loss = Column(Float)
    bandwidth_mbps = Column(Float)
    details = Column(JSON)
    tested_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    device = relationship("Device", back_populates="test_results")


class ErrorLog(Base):
    """Error log table - stores errors and resolutions"""
    __tablename__ = "error_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"))
    error_type = Column(String(100))
    error_message = Column(Text)
    error_code = Column(String(50))
    resolution_attempted = Column(Boolean, default=False)
    resolution_method = Column(String(200))
    resolution_status = Column(String(50))  # Resolved, Pending, Escalated
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime)
    
    # Relationships
    device = relationship("Device", back_populates="errors")


class TopologyNode(Base):
    """Topology nodes for graph visualization"""
    __tablename__ = "topology_nodes"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
    parent_node_id = Column(Integer, ForeignKey("topology_nodes.id"))
    node_type = Column(String(50))  # Root, Intermediate, Leaf
    level = Column(Integer)  # Hierarchy level
    position_x = Column(Float)
    position_y = Column(Float)
    status_color = Column(String(20))  # Green, Red, Yellow, Blue
    
    # Relationships
    children = relationship("TopologyNode", backref="parent", remote_side=[id])


class ConfigurationProfile(Base):
    """AI learning - stores successful configuration profiles"""
    __tablename__ = "configuration_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor = Column(String(100), nullable=False)
    model = Column(String(200), nullable=False)
    firmware_range = Column(String(100))
    profile_name = Column(String(100))
    config_template = Column(JSON)
    success_rate = Column(Float, default=0.0)
    usage_count = Column(Integer, default=0)
    last_used = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)


class AuditReport(Base):
    """Audit reports table"""
    __tablename__ = "audit_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(String(50), unique=True, index=True)
    deployment_id = Column(String(50))
    devices_configured = Column(Integer)
    devices_successful = Column(Integer)
    devices_failed = Column(Integer)
    topology_snapshot = Column(JSON)
    report_path = Column(String(500))
    email_sent = Column(Boolean, default=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    recipients = Column(JSON)
