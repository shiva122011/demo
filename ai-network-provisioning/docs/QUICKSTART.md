# AI Network Provisioning - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Prerequisites
- Python 3.11 or higher
- PostgreSQL 15+
- Redis 7+

### Step 1: Clone & Setup

```bash
cd ai-network-provisioning

# Run setup script
chmod +x scripts/setup.sh
./scripts/setup.sh
```

### Step 2: Configure Environment

Edit `backend/.env`:
```bash
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/network_provisioning
SECRET_KEY=your-super-secret-key-here
```

### Step 3: Start Services

```bash
# Start PostgreSQL (Linux)
sudo systemctl start postgresql

# Start Redis
sudo systemctl start redis

# Or use Docker
docker run -d --name postgres -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:15
docker run -d --name redis -p 6379:6379 redis:7
```

### Step 4: Run Application

```bash
cd backend
source venv/bin/activate
python main.py
```

### Step 5: Access System

- **API:** http://localhost:8000
- **Interactive Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

---

## 📡 First Configuration Workflow

### 1. Scan for Devices
```bash
curl -X POST "http://localhost:8000/api/devices/scan" \
  -H "Content-Type: application/json" \
  -d '{"ip_range": "192.168.1.0/24"}'
```

### 2. Identify Device
```bash
curl -X POST "http://localhost:8000/api/devices/AA:BB:CC:DD:EE:FF/identify?ip_address=192.168.1.1"
```

### 3. Apply Configuration
```bash
curl -X POST "http://localhost:8000/api/devices/1/configure" \
  -H "Content-Type: application/json" \
  -d '{
    "wan_type": "DHCP",
    "lan_ip": "192.168.88.1",
    "dns_primary": "8.8.8.8",
    "enable_dhcp": true
  }'
```

### 4. Verify Configuration
```bash
curl -X POST "http://localhost:8000/api/devices/1/verify"
```

### 5. View Dashboard
```bash
curl "http://localhost:8000/api/dashboard/summary"
```

---

## 🔧 Common Tasks

### Add a New Device Manually
```bash
curl -X POST "http://localhost:8000/api/devices" \
  -H "Content-Type: application/json" \
  -d '{
    "mac_address": "00:1A:2B:3C:4D:5E",
    "vendor": "MikroTik",
    "model": "RB750Gr3",
    "device_type": "Router",
    "ip_address": "192.168.88.1"
  }'
```

### Generate Report
```bash
curl -X POST "http://localhost:8000/api/reports/generate?deployment_id=DEP001"
```

### Get Topology
```bash
curl "http://localhost:8000/api/topology"
```

---

## 🎯 Understanding Status Codes

| Status | Color | Meaning |
|--------|-------|---------|
| RAW | Blue | Factory default, undetected |
| UNCONFIGURED | Blue | Identified but not configured |
| CONFIGURING | Yellow | Configuration in progress |
| CONFIGURED | Green | Successfully configured |
| ERROR | Red | Configuration failed |

---

## 🐛 Troubleshooting

### Database Connection Error
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Test connection
psql -U postgres -h localhost -d network_provisioning
```

### Redis Connection Error
```bash
# Check Redis is running
sudo systemctl status redis

# Test connection
redis-cli ping
```

### Permission Issues
```bash
# Fix virtual environment permissions
chmod -R 755 backend/venv
```

### Port Already in Use
```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill -9 <PID>
```

---

## 📚 Next Steps

1. **Read Full Documentation:** `docs/TECHNICAL_DOCS.md`
2. **Explore API:** http://localhost:8000/docs
3. **Configure AI Models:** See AI Engine documentation
4. **Set Up Frontend:** Build React dashboard
5. **Deploy to Production:** Follow deployment guide

---

## 💡 Tips

- Always change default credentials before production
- Enable HTTPS for API endpoints in production
- Regularly backup your database
- Monitor logs at `backend/logs/app.log`
- Use WebSocket `/ws/pipeline` for real-time updates

---

**Need Help?** Check the full technical documentation or review the API docs at `/docs`.
