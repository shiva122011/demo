# AI Network Provisioning - Database Setup

## PostgreSQL Schema

```sql
-- Create database
CREATE DATABASE network_provisioning;

-- Connect to database
\c network_provisioning;

-- Enable UUID extension (optional)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Devices table
CREATE TABLE devices (
    id SERIAL PRIMARY KEY,
    mac_address VARCHAR(17) UNIQUE NOT NULL,
    vendor VARCHAR(100),
    model VARCHAR(200),
    firmware_version VARCHAR(50),
    serial_number VARCHAR(100),
    device_type VARCHAR(50),
    ip_address VARCHAR(15),
    status VARCHAR(20) DEFAULT 'RAW',
    connection_port VARCHAR(50),
    physical_interface VARCHAR(50),
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    configured_at TIMESTAMP,
    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for devices
CREATE INDEX idx_devices_mac ON devices(mac_address);
CREATE INDEX idx_devices_status ON devices(status);
CREATE INDEX idx_devices_type ON devices(device_type);

-- Configurations table
CREATE TABLE configurations (
    id SERIAL PRIMARY KEY,
    device_id INTEGER REFERENCES devices(id) ON DELETE CASCADE,
    config_type VARCHAR(50),
    wan_type VARCHAR(20),
    wan_ip VARCHAR(15),
    lan_ip VARCHAR(15),
    subnet_mask VARCHAR(15),
    dhcp_pool_start VARCHAR(15),
    dhcp_pool_end VARCHAR(15),
    dns_primary VARCHAR(15),
    dns_secondary VARCHAR(15),
    vlan_config JSONB,
    firewall_rules JSONB,
    nat_rules JSONB,
    acl_policies JSONB,
    config_template TEXT,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Test results table
CREATE TABLE test_results (
    id SERIAL PRIMARY KEY,
    device_id INTEGER REFERENCES devices(id) ON DELETE CASCADE,
    test_type VARCHAR(50),
    test_target VARCHAR(100),
    status VARCHAR(20),
    latency_ms FLOAT,
    packet_loss FLOAT,
    bandwidth_mbps FLOAT,
    details JSONB,
    tested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Error logs table
CREATE TABLE error_logs (
    id SERIAL PRIMARY KEY,
    device_id INTEGER REFERENCES devices(id) ON DELETE SET NULL,
    error_type VARCHAR(100),
    error_message TEXT,
    error_code VARCHAR(50),
    resolution_attempted BOOLEAN DEFAULT FALSE,
    resolution_method VARCHAR(200),
    resolution_status VARCHAR(50),
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);

-- Topology nodes table
CREATE TABLE topology_nodes (
    id SERIAL PRIMARY KEY,
    device_id INTEGER REFERENCES devices(id) ON DELETE CASCADE,
    parent_node_id INTEGER REFERENCES topology_nodes(id),
    node_type VARCHAR(50),
    level INTEGER,
    position_x FLOAT,
    position_y FLOAT,
    status_color VARCHAR(20)
);

-- Configuration profiles table (AI Learning)
CREATE TABLE configuration_profiles (
    id SERIAL PRIMARY KEY,
    vendor VARCHAR(100) NOT NULL,
    model VARCHAR(200) NOT NULL,
    firmware_range VARCHAR(100),
    profile_name VARCHAR(100),
    config_template JSONB,
    success_rate FLOAT DEFAULT 0.0,
    usage_count INTEGER DEFAULT 0,
    last_used TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Audit reports table
CREATE TABLE audit_reports (
    id SERIAL PRIMARY KEY,
    report_id VARCHAR(50) UNIQUE,
    deployment_id VARCHAR(50),
    devices_configured INTEGER,
    devices_successful INTEGER,
    devices_failed INTEGER,
    topology_snapshot JSONB,
    report_path VARCHAR(500),
    email_sent BOOLEAN DEFAULT FALSE,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    recipients JSONB
);

-- Insert sample configuration profiles
INSERT INTO configuration_profiles (vendor, model, profile_name, config_template, success_rate) VALUES
('MikroTik', 'RB750Gr3', 'mikrotik_hex_default', '{"wan_type": "DHCP", "lan_ip": "192.168.88.1"}', 0.95),
('TP-Link', 'Archer C7', 'tplink_archer_c7_default', '{"wan_type": "DHCP", "lan_ip": "192.168.0.1"}', 0.93),
('Cisco', 'ISR4321', 'cisco_isr4321_default', '{"wan_type": "DHCP", "lan_ip": "192.168.1.1"}', 0.97),
('Ubiquiti', 'EdgeRouter X', 'ubiquiti_edgerouter_x_default', '{"wan_type": "DHCP", "lan_ip": "192.168.1.1"}', 0.94);

-- Create views for dashboard
CREATE VIEW dashboard_summary AS
SELECT 
    COUNT(*) as total_devices,
    COUNT(CASE WHEN status = 'RAW' THEN 1 END) as raw_devices,
    COUNT(CASE WHEN status = 'CONFIGURING' THEN 1 END) as configuring_devices,
    COUNT(CASE WHEN status = 'CONFIGURED' THEN 1 END) as configured_devices,
    COUNT(CASE WHEN status = 'ERROR' THEN 1 END) as error_devices,
    ROUND(COUNT(CASE WHEN status = 'CONFIGURED' THEN 1 END)::numeric / NULLIF(COUNT(*), 0) * 100, 2) as success_rate
FROM devices;

-- Grant permissions (adjust as needed)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO your_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO your_user;
```

## Redis Configuration

Redis is used for:
- Caching device discovery results
- Real-time pipeline status
- WebSocket message broadcasting
- Session management

### Key Patterns
```
device:discovery:{mac_address}     # Device discovery cache
pipeline:status:{deployment_id}    # Pipeline progress
session:{user_id}                  # User sessions
websocket:connections              # Active WebSocket connections
```

## Neo4j Graph Database (Optional)

For advanced topology visualization and relationship mapping:

```cypher
// Create device node
CREATE (d:Device {
    mac_address: '00:1A:2B:3C:4D:5E',
    vendor: 'MikroTik',
    model: 'RB750Gr3',
    ip_address: '192.168.88.1',
    status: 'CONFIGURED'
})

// Create relationships
MATCH (router:Device {device_type: 'Router'})
MATCH (switch:Device {device_type: 'Switch'})
CREATE (router)-[:CONNECTED_TO]->(switch)

// Query topology
MATCH path = (r:Router)-[*]-(e:`End Device`)
RETURN path
```

## Migration Commands

Using SQLAlchemy Alembic (recommended):
```bash
# Install alembic
pip install alembic

# Initialize
alembic init alembic

# Create migration
alembic revision --autogenerate -m "Initial schema"

# Apply migration
alembic upgrade head
```
