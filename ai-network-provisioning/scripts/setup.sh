#!/bin/bash

# AI Network Provisioning System - Setup Script

echo "🚀 AI Network Provisioning System v2.0"
echo "========================================"
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check Python version
echo -e "${BLUE}Checking Python version...${NC}"
python_version=$(python3 --version 2>&1)
echo "✓ $python_version"

# Create virtual environment
echo -e "${BLUE}Creating virtual environment...${NC}"
cd backend
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo -e "${BLUE}Upgrading pip...${NC}"
pip install --upgrade pip

# Install dependencies
echo -e "${BLUE}Installing dependencies (this may take a few minutes)...${NC}"
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Dependencies installed successfully${NC}"
else
    echo -e "${RED}✗ Failed to install dependencies${NC}"
    exit 1
fi

# Copy environment file
if [ ! -f ".env" ]; then
    echo -e "${BLUE}Creating .env file from template...${NC}"
    cp .env.example .env
    echo "✓ .env file created - Please update with your settings"
else
    echo "✓ .env file already exists"
fi

# Create necessary directories
echo -e "${BLUE}Creating directories...${NC}"
mkdir -p logs reports models

# Initialize database (if PostgreSQL is running)
echo -e "${BLUE}Checking database setup...${NC}"
echo "Note: Please ensure PostgreSQL is running and configured in .env"
echo "      Database will be initialized on first application start"

echo ""
echo "========================================"
echo -e "${GREEN}✓ Setup Complete!${NC}"
echo ""
echo "Next steps:"
echo "1. Update backend/.env with your database credentials"
echo "2. Start PostgreSQL and Redis services"
echo "3. Run the application: python main.py"
echo "4. Access API at: http://localhost:8000"
echo "5. View docs at: http://localhost:8000/docs"
echo ""
echo -e "${BLUE}📡 Ready to deploy autonomous network provisioning!${NC}"
