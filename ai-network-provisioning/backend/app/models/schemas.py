from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class DeviceStatus(str, Enum):
    RAW = "RAW"
    UNCONFIGURED = "UNCONFIGURED"
    CONFIGURING = "CONFIGURING"
    CONFIGURED = "CONFIGURED"
    ERROR = "ERROR"


class TestStatus(str, Enum):
    SUCCESS = "Success"
    FAILED = "Failed"
    TIMEOUT = "Timeout"


class DeviceBase(BaseModel):
    mac_address: str = Field(..., pattern="^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$")
    vendor: Optional[str] = None
    model: Optional[str] = None
    firmware_version: Optional[str] = None
    device_type: Optional[str] = None
    ip_address: Optional[str] = None
    status: DeviceStatus = DeviceStatus.RAW
    connection_port: Optional[str] = None
    physical_interface: Optional[str] = None


class DeviceCreate(DeviceBase):
    pass


class DeviceResponse(DeviceBase):
    id: int
    serial_number: Optional[str] = None
    discovered_at: datetime
    configured_at: Optional[datetime] = None
    last_seen: datetime
    
    class Config:
        from_attributes = True


class ConfigurationBase(BaseModel):
    config_type: str
    wan_type: Optional[str] = None
    wan_ip: Optional[str] = None
    lan_ip: Optional[str] = None
    subnet_mask: Optional[str] = None
    dhcp_pool_start: Optional[str] = None
    dhcp_pool_end: Optional[str] = None
    dns_primary: Optional[str] = None
    dns_secondary: Optional[str] = None
    vlan_config: Optional[Dict[str, Any]] = None
    firewall_rules: Optional[Dict[str, Any]] = None
    nat_rules: Optional[Dict[str, Any]] = None
    acl_policies: Optional[Dict[str, Any]] = None


class ConfigurationCreate(ConfigurationBase):
    device_id: int
    config_template: Optional[str] = None


class ConfigurationResponse(ConfigurationBase):
    id: int
    applied_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True


class TestResultBase(BaseModel):
    test_type: str
    test_target: str
    status: TestStatus
    latency_ms: Optional[float] = None
    packet_loss: Optional[float] = None
    bandwidth_mbps: Optional[float] = None
    details: Optional[Dict[str, Any]] = None


class TestResultCreate(TestResultBase):
    device_id: int


class TestResultResponse(TestResultBase):
    id: int
    tested_at: datetime
    
    class Config:
        from_attributes = True


class ErrorLogBase(BaseModel):
    error_type: str
    error_message: str
    error_code: Optional[str] = None
    resolution_attempted: bool = False
    resolution_method: Optional[str] = None
    resolution_status: Optional[str] = None
    retry_count: int = 0


class ErrorLogCreate(ErrorLogBase):
    device_id: Optional[int] = None


class ErrorLogResponse(ErrorLogBase):
    id: int
    device_id: Optional[int] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class TopologyNodeBase(BaseModel):
    device_id: int
    parent_node_id: Optional[int] = None
    node_type: str
    level: int
    status_color: str = "Blue"


class TopologyNodeResponse(TopologyNodeBase):
    id: int
    position_x: Optional[float] = None
    position_y: Optional[float] = None
    
    class Config:
        from_attributes = True


class ConfigurationProfileBase(BaseModel):
    vendor: str
    model: str
    firmware_range: Optional[str] = None
    profile_name: str
    config_template: Dict[str, Any]
    success_rate: float = 0.0
    usage_count: int = 0


class ConfigurationProfileCreate(ConfigurationProfileBase):
    pass


class ConfigurationProfileResponse(ConfigurationProfileBase):
    id: int
    last_used: Optional[datetime] = None
    created_at: datetime
    is_active: bool
    
    class Config:
        from_attributes = True


class PipelineStep(BaseModel):
    step_number: int
    step_name: str
    status: str  # Pending, In Progress, Completed, Failed
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    message: Optional[str] = None


class PipelineStatus(BaseModel):
    deployment_id: str
    current_step: int
    total_steps: int
    overall_status: str
    steps: List[PipelineStep]
    started_at: datetime
    updated_at: datetime


class DashboardSummary(BaseModel):
    total_devices: int
    raw_devices: int
    configuring_devices: int
    configured_devices: int
    error_devices: int
    active_deployments: int
    success_rate: float


class ReportRequest(BaseModel):
    deployment_id: str
    include_topology: bool = True
    include_test_results: bool = True
    include_error_logs: bool = True
    format: str = "pdf"


class EmailNotification(BaseModel):
    recipients: List[str]
    subject: str
    body: str
    attachments: Optional[List[str]] = None
