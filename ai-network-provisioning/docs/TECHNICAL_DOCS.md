# AI-Based Autonomous Network Provisioning System
## Technical Documentation

### Version 2.0

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [Core Components](#core-components)
4. [Process Flow](#process-flow)
5. [API Reference](#api-reference)
6. [Database Schema](#database-schema)
7. [Deployment Guide](#deployment-guide)
8. [Security Framework](#security-framework)

---

## Executive Summary

This system is a fully autonomous AI-driven network provisioning platform designed to:

- ✅ Detect raw (factory default) routers automatically
- ✅ Identify device model, firmware, and vendor
- ✅ Apply intelligent model-based configuration
- ✅ Auto-configure downstream switches and end devices
- ✅ Automatically map full network topology
- ✅ Provide real-time graphical dashboard visualization
- ✅ Run automated verification & health testing
- ✅ Store all device records in a structured database
- ✅ Learn from previous configurations (AI memory-based automation)
- ✅ Generate complete audit reports
- ✅ Handle errors autonomously using AI logic

---

## System Architecture

### Core Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    DASHBOARD LAYER                          │
│         (Real-time Visualization & Control)                 │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                     API LAYER                               │
│              (FastAPI REST + WebSocket)                     │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                  SERVICE LAYER                              │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐  │
│  │ Device   │  Device  │   Config │   Verify │  Error   │  │
│  │ Detector │Identifier│  Engine  │  Engine  │ Handler  │  │
│  └──────────┴──────────┴──────────┴──────────┴──────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                   DATA LAYER                                │
│     PostgreSQL    │    Redis     │    Neo4j (Graph)        │
└─────────────────────────────────────────────────────────────┘
```

---

## Core Components

### 1. Device Detection Layer
**Location:** `backend/app/services/device_detector.py`

**Features:**
- ARP-based network scanning
- MAC OUI vendor lookup
- Zero-touch detection
- Real-time monitoring

**Methods:**
```python
scan_network_arp(ip_range)      # Scan network for devices
detect_raw_device_by_mac(mac)   # Check if device is factory default
monitor_for_new_devices()       # Continuous monitoring
```

### 2. AI Identification Engine
**Location:** `backend/app/services/device_identifier.py`

**Features:**
- HTTP/HTTPS banner analysis
- SSH banner fingerprinting
- SNMP probing
- ML-based classification
- Profile matching

**Identification Methods:**
1. HTTP_BANNER - Web interface analysis
2. SSH_BANNER - SSH connection banner
3. SNMP - Simple Network Management Protocol
4. MAC_OUI - Vendor lookup from MAC address

### 3. Configuration Engine
**Location:** `backend/app/services/config_engine.py`

**Features:**
- Multi-vendor support (MikroTik, Cisco, TP-Link, Ubiquiti)
- Hierarchical configuration (Router → Switch → End Device)
- Template-based deployment
- Rollback capability

**Configuration Steps:**
1. Establish SSH/Telnet connection
2. Apply base configuration (WAN, LAN, DHCP, DNS)
3. Apply firewall rules
4. Apply NAT rules
5. Configure VLANs (if required)
6. Save configuration

### 4. Verification Engine
**Location:** `backend/app/services/verification_engine.py`

**Tests Performed:**
- Internal ping (gateway)
- External ping (8.8.8.8)
- DNS resolution
- Port availability (22, 80, 443)
- Latency measurement
- Path verification

**Status Codes:**
- 🟢 PASS - All tests successful
- 🟡 PARTIAL_PASS - 70%+ tests successful
- 🔴 FAIL - Less than 70% success

---

## Process Flow

### Phase 1: Device Detection
```
Device Connected → MAC Detected → Status: RAW → Dashboard Pop-up
```

### Phase 2: AI Identification
```
Probe Device → Analyze Banners → Match Model → Select Profile
```

### Phase 3: Configuration Selection
```
Evaluate Network → Check Requirements → AI Selects Template
```

### Phase 4: Multi-Level Configuration
```
Router Config → Test → Green Signal → Switch Config → Test → End Devices
```

### Phase 5-12: Complete Pipeline
```
Detection → ID → Config → Rules → Verify → Topology → Report → Learn
```

---

## API Reference

### Base URL
```
http://localhost:8000
```

### Endpoints

#### Device Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/devices/scan` | Scan network for devices |
| POST | `/api/devices/{mac}/identify` | Identify device by MAC |
| GET | `/api/devices` | List all devices |
| POST | `/api/devices` | Register new device |
| GET | `/api/devices/{id}` | Get device details |
| POST | `/api/devices/{id}/configure` | Configure device |

#### Verification
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/devices/{id}/verify` | Run verification tests |
| POST | `/api/verify/path` | Verify network path |

#### Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/summary` | Get statistics |
| GET | `/api/pipeline/status/{id}` | Pipeline progress |
| GET | `/api/topology` | Network topology |

#### Reporting
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/reports/generate` | Generate report |
| POST | `/api/reports/email` | Email report |

#### WebSocket
| Endpoint | Description |
|----------|-------------|
| `/ws/pipeline` | Real-time pipeline updates |

---

## Database Schema

### Tables

#### devices
Stores all network devices
- id, mac_address, vendor, model, firmware_version
- device_type, ip_address, status
- discovered_at, configured_at, last_seen

#### configurations
Device configuration records
- device_id, config_type, wan_type, lan_ip
- dhcp_pool, dns_settings, vlan_config
- firewall_rules, nat_rules, acl_policies

#### test_results
Verification test results
- device_id, test_type, test_target
- status, latency_ms, packet_loss

#### error_logs
Error tracking and resolution
- device_id, error_type, error_message
- resolution_method, resolution_status

#### configuration_profiles
AI learning database
- vendor, model, profile_name
- config_template, success_rate, usage_count

---

## Deployment Guide

### Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Node.js 18+ (for frontend)

### Installation

```bash
# Clone repository
cd ai-network-provisioning/backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Start services
# PostgreSQL, Redis must be running

# Run application
python main.py
```

### Docker Deployment (Future)
```yaml
version: '3.8'
services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
  postgres:
    image: postgres:15
  redis:
    image: redis:7
```

---

## Security Framework

### Features
- ✅ AES-256 encrypted credential storage
- ✅ SSH-based secure communication
- ✅ Role-based access control (RBAC)
- ✅ Audit logging
- ✅ Configuration rollback
- ✅ Version control for templates

### Best Practices
1. Change default credentials before deployment
2. Use strong SECRET_KEY in production
3. Enable HTTPS for API endpoints
4. Implement rate limiting
5. Regular security audits

---

## Status Indicators

| Color | Status | Meaning |
|-------|--------|---------|
| 🟢 | Green | Working/Configured |
| 🔴 | Red | Error/Failed |
| 🟡 | Yellow | Configuring/In Progress |
| 🔵 | Blue | Pending |

---

## Support

For issues and feature requests, please refer to the project documentation.

**Version:** 2.0  
**Last Updated:** 2024
