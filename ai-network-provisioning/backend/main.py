# AI Network Provisioning System - Main Entry Point

from app.api.routes import app

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting AI Network Provisioning System v2.0")
    print("=" * 60)
    print("📡 Autonomous Network Configuration Platform")
    print("🤖 AI-Driven Device Detection & Configuration")
    print("🔄 Zero-Touch Deployment System")
    print("=" * 60)
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
