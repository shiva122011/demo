from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Dict, Optional
import asyncio
import json
from datetime import datetime

from app.core.config import settings
from app.core.database import get_db, init_db
from app.models.schemas import (
    DeviceCreate, DeviceResponse, ConfigurationCreate, ConfigurationResponse,
    TestResultResponse, PipelineStatus, DashboardSummary
)
from app.services.device_detector import detector
from app.services.device_identifier import identifier
from app.services.config_engine import config_engine
from app.services.verification_engine import verification_engine

# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Based Autonomous Network Provisioning & Configuration System"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database and services on startup"""
    init_db()
    print(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} started")


# ============================================================================
# DEVICE MANAGEMENT ENDPOINTS
# ============================================================================

@app.post("/api/devices/scan", response_model=List[Dict])
async def scan_devices(ip_range: str = "192.168.1.0/24"):
    """
    Phase 1: Scan network for devices
    Auto-detects raw/factory default devices
    """
    devices = detector.scan_network_arp(ip_range)
    return {"detected_devices": devices, "count": len(devices)}


@app.post("/api/devices/{mac_address}/identify")
async def identify_device(mac_address: str, ip_address: str):
    """
    Phase 2: AI Device Identification
    Identifies vendor, model, firmware, and recommends configuration profile
    """
    device_info = await identifier.identify_device(ip_address, mac_address)
    return device_info


@app.get("/api/devices", response_model=List[DeviceResponse])
async def list_devices(db=Depends(get_db)):
    """List all discovered devices"""
    from app.models.database import Device
    devices = db.query(Device).all()
    return devices


@app.post("/api/devices", response_model=DeviceResponse)
async def create_device(device: DeviceCreate, db=Depends(get_db)):
    """Manually register a device"""
    from app.models.database import Device
    db_device = Device(**device.dict())
    db.add(db_device)
    db.commit()
    db.refresh(db_device)
    return db_device


@app.get("/api/devices/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: int, db=Depends(get_db)):
    """Get device details"""
    from app.models.database import Device
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


# ============================================================================
# CONFIGURATION ENDPOINTS
# ============================================================================

@app.post("/api/devices/{device_id}/configure")
async def configure_device(device_id: int, config_profile: Dict, db=Depends(get_db)):
    """
    Phase 3 & 4: Apply configuration to device
    Intelligent configuration based on AI-selected profile
    """
    from app.models.database import Device
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    device_info = {
        "ip_address": device.ip_address,
        "mac_address": device.mac_address,
        "vendor": device.vendor,
        "model": device.model,
        "device_type": device.device_type
    }
    
    result = await config_engine.configure_device(device_info, config_profile)
    
    # Update device status
    if result["status"] in ["SUCCESS", "PARTIAL_SUCCESS"]:
        device.status = "CONFIGURED"
        device.configured_at = datetime.utcnow()
    else:
        device.status = "ERROR"
    
    db.commit()
    
    return result


@app.post("/api/deployments/hierarchy")
async def deploy_hierarchy(devices: List[Dict], hierarchy: Dict):
    """
    Phase 4: Multi-Level Auto Configuration
    Configure Router → Switches → End Devices in order
    """
    result = await config_engine.configure_hierarchy(devices, hierarchy)
    return result


# ============================================================================
# VERIFICATION ENDPOINTS
# ============================================================================

@app.post("/api/devices/{device_id}/verify")
async def verify_device(device_id: int, db=Depends(get_db)):
    """
    Phase 7: Autonomous Verification & Testing
    Run comprehensive connectivity and health tests
    """
    from app.models.database import Device
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    device_info = {
        "ip_address": device.ip_address,
        "mac_address": device.mac_address
    }
    
    result = await verification_engine.verify_device(device_info)
    return result


@app.post("/api/verify/path")
async def verify_path(path: List[Dict]):
    """
    Verify connectivity through a network path
    Tests each segment separately (Router → Switch → PC)
    """
    result = await verification_engine.verify_connectivity_path(path)
    return result


# ============================================================================
# DASHBOARD & MONITORING ENDPOINTS
# ============================================================================

@app.get("/api/dashboard/summary", response_model=DashboardSummary)
async def get_dashboard_summary(db=Depends(get_db)):
    """Get dashboard summary statistics"""
    from app.models.database import Device
    from sqlalchemy import func
    
    total = db.query(func.count(Device.id)).scalar()
    raw = db.query(func.count(Device.id)).filter(Device.status == "RAW").scalar()
    configuring = db.query(func.count(Device.id)).filter(Device.status == "CONFIGURING").scalar()
    configured = db.query(func.count(Device.id)).filter(Device.status == "CONFIGURED").scalar()
    error = db.query(func.count(Device.id)).filter(Device.status == "ERROR").scalar()
    
    success_rate = (configured / total * 100) if total > 0 else 0
    
    return DashboardSummary(
        total_devices=total,
        raw_devices=raw,
        configuring_devices=configuring,
        configured_devices=configured,
        error_devices=error,
        active_deployments=0,
        success_rate=success_rate
    )


@app.get("/api/pipeline/status/{deployment_id}")
async def get_pipeline_status(deployment_id: str):
    """Get real-time pipeline status for a deployment"""
    # In production, this would query Redis or database for live status
    return PipelineStatus(
        deployment_id=deployment_id,
        current_step=1,
        total_steps=12,
        overall_status="IN_PROGRESS",
        steps=[],
        started_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


# ============================================================================
# TOPOLOGY ENDPOINTS
# ============================================================================

@app.get("/api/topology")
async def get_topology(db=Depends(get_db)):
    """Get network topology for visualization"""
    from app.models.database import Device, TopologyNode
    
    devices = db.query(Device).all()
    nodes = []
    links = []
    
    for device in devices:
        nodes.append({
            "id": device.id,
            "label": f"{device.vendor or 'Unknown'}\n{device.ip_address or 'N/A'}",
            "type": device.device_type or "Unknown",
            "status": device.status,
            "mac": device.mac_address
        })
    
    # In production, links would be determined by actual topology discovery
    return {"nodes": nodes, "links": links}


# ============================================================================
# REPORTING ENDPOINTS
# ============================================================================

@app.post("/api/reports/generate")
async def generate_report(deployment_id: str, include_topology: bool = True):
    """
    Phase 10: Generate comprehensive deployment report
    Includes device info, configuration summary, test results, errors
    """
    report = {
        "report_id": f"RPT-{deployment_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        "deployment_id": deployment_id,
        "generated_at": datetime.utcnow().isoformat(),
        "summary": {
            "devices_configured": 0,
            "success_rate": 0,
            "errors_encountered": 0
        },
        "include_topology": include_topology
    }
    
    # In production, this would generate PDF using reportlab
    return report


@app.post("/api/reports/email")
async def send_report_email(recipients: List[str], report_id: str):
    """
    Phase 11: Email report to stakeholders
    Sends PDF report with topology snapshot and backup files
    """
    result = {
        "status": "SENT",
        "recipients": recipients,
        "report_id": report_id,
        "sent_at": datetime.utcnow().isoformat()
    }
    
    # In production, this would send email via SMTP
    return result


# ============================================================================
# WEBSOCKET FOR REAL-TIME UPDATES
# ============================================================================

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


@app.websocket("/ws/pipeline")
async def pipeline_websocket(websocket: WebSocket):
    """
    Phase 12: Real-time pipeline visualization via WebSocket
    Streams live progress updates to dashboard
    """
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Process incoming messages if needed
            # For now, just acknowledge
            await websocket.send_json({"status": "received", "message": data})
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "timestamp": datetime.utcnow().isoformat()
    }


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
