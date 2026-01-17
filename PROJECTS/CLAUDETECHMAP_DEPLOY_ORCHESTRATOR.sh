#!/bin/bash
# CLAUDETECHMAP Deployment Orchestrator
# Master deployment script for all strategies

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 CLAUDETECHMAP Deployment Orchestrator${NC}"
echo -e "${BLUE}===========================================${NC}"

# Function to print colored messages
log_info() { echo -e "${BLUE}ℹ️  $1${NC}"; }
log_success() { echo -e "${GREEN}✅ $1${NC}"; }
log_warning() { echo -e "${YELLOW}⚠️  $1${NC}"; }
log_error() { echo -e "${RED}❌ $1${NC}"; }

# Function to check system resources
check_resources() {
    log_info "Checking system resources..."

    # Memory check
    TOTAL_MEM=$(free -m | awk '/^Mem:/{print $2}')
    USED_MEM=$(free -m | awk '/^Mem:/{print $3}')
    FREE_MEM=$(free -m | awk '/^Mem:/{print $7}')

    echo "💾 Memory: ${USED_MEM}MB used / ${TOTAL_MEM}MB total (${FREE_MEM}MB available)"

    # Disk check
    DISK_USAGE=$(df / | awk 'NR==2{print $5}' | sed 's/%//')
    DISK_AVAIL=$(df -h / | awk 'NR==2{print $4}')

    echo "💽 Disk: ${DISK_USAGE}% used (${DISK_AVAIL} available)"

    # CPU check
    CPU_COUNT=$(nproc)
    LOAD_AVG=$(uptime | awk -F'load average:' '{print $2}' | awk '{print $1}' | sed 's/,//')

    echo "🖥️  CPU: ${CPU_COUNT} cores, load average: ${LOAD_AVG}"

    # Resource warnings
    if [ "$DISK_USAGE" -gt 95 ]; then
        log_error "Critical: Disk usage above 95%!"
        echo "   Please run disk cleanup before deployment."
        return 1
    elif [ "$DISK_USAGE" -gt 90 ]; then
        log_warning "High disk usage detected (${DISK_USAGE}%). Consider cleanup."
    fi

    if [ "$FREE_MEM" -lt 500 ]; then
        log_warning "Low available memory (${FREE_MEM}MB). Monitor during deployment."
    fi

    log_success "Resource check completed"
    return 0
}

# Function to check port availability
check_ports() {
    log_info "Checking port availability..."

    local ports=(8002 8003 8004 8005 4004 4005)
    local available_ports=()
    local used_ports=()

    for port in "${ports[@]}"; do
        if ! netstat -tuln 2>/dev/null | grep -q ":$port "; then
            available_ports+=($port)
        else
            used_ports+=($port)
        fi
    done

    if [ ${#available_ports[@]} -gt 0 ]; then
        echo "🟢 Available ports: ${available_ports[*]}"
    fi

    if [ ${#used_ports[@]} -gt 0 ]; then
        echo "🔴 Used ports: ${used_ports[*]}"
    fi
}

# Function to show deployment menu
show_menu() {
    echo ""
    echo -e "${BLUE}📋 Available Deployment Strategies:${NC}"
    echo ""
    echo "1) 🚨 Emergency Deployment (FASTEST - 2-4 hours)"
    echo "   • SQLite + REST system that works immediately"
    echo "   • Zero risk, minimal resources"
    echo "   • Port 8003, ready for immediate use"
    echo ""
    echo "2) 🔄 Hybrid Architecture (RECOMMENDED - 1 day)"
    echo "   • Legacy + modern system integration"
    echo "   • Feature flag-based gradual migration"
    echo "   • Zero downtime, automatic fallback"
    echo ""
    echo "3) 🟢 Blue-Green Migration (SAFE - 1-2 days)"
    echo "   • Seamless production transition"
    echo "   • Shared database, separate environments"
    echo "   • 30-second downtime for traffic switch"
    echo ""
    echo "4) 🐳 Containerized Deployment (ADVANCED - 2-3 days)"
    echo "   • Docker-based scalable solution"
    echo "   • Resource-optimized containers"
    echo "   • Requires disk space cleanup first"
    echo ""
    echo "5) 📈 Progressive Rollout (GRADUAL - 3-4 weeks)"
    echo "   • Feature-by-feature migration"
    echo "   • A/B testing capabilities"
    echo "   • Minimal risk, maximum learning"
    echo ""
    echo "6) ⚙️  Resource-Optimized VM (EFFICIENT - 3-5 days)"
    echo "   • Maximum efficiency for single VM"
    echo "   • PM2 process management"
    echo "   • Database and system optimization"
    echo ""
    echo "7) 🔧 System Cleanup & Resource Management"
    echo "   • Free disk space, optimize system"
    echo "   • Prepare for other deployment strategies"
    echo ""
    echo "8) 📊 System Status & Monitoring"
    echo "   • Check running deployments"
    echo "   • System health dashboard"
    echo ""
    echo "0) Exit"
    echo ""
}

# Function for emergency deployment
deploy_emergency() {
    log_info "Starting Emergency Deployment..."

    if [ ! -f "/home/nicktrevean/PROJECTS/CLAUDETECHMAP_EMERGENCY_DEPLOY.sh" ]; then
        log_error "Emergency deployment script not found!"
        return 1
    fi

    log_info "Running emergency deployment script..."
    bash /home/nicktrevean/PROJECTS/CLAUDETECHMAP_EMERGENCY_DEPLOY.sh

    log_success "Emergency deployment completed!"
    echo ""
    echo -e "${GREEN}🎯 Access your working application at:${NC}"
    echo -e "${GREEN}   http://10.0.0.24:8003${NC}"
    echo ""
    echo "Press Enter to continue..."
    read
}

# Function for hybrid deployment
deploy_hybrid() {
    log_info "Starting Hybrid Architecture Deployment..."

    if [ ! -f "/home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID_SETUP.sh" ]; then
        log_error "Hybrid setup script not found!"
        return 1
    fi

    log_info "Setting up hybrid architecture..."
    bash /home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID_SETUP.sh

    log_success "Hybrid architecture setup completed!"
    echo ""
    echo -e "${GREEN}🎯 Deploy the hybrid system with:${NC}"
    echo -e "${GREEN}   cd /home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID${NC}"
    echo -e "${GREEN}   ./scripts/deploy.sh${NC}"
    echo ""
    echo "Press Enter to continue..."
    read
}

# Function for system cleanup
system_cleanup() {
    log_info "Starting System Cleanup..."

    echo "This will clean up:"
    echo "• node_modules directories (can be restored)"
    echo "• System caches and temporary files"
    echo "• Old log files"
    echo ""
    echo -n "Continue? (y/N): "
    read -r response

    if [[ "$response" =~ ^[Yy]$ ]]; then
        log_info "Cleaning node_modules directories..."
        find /home/nicktrevean/PROJECTS -name "node_modules" -type d -exec rm -rf {} + 2>/dev/null || true

        log_info "Cleaning system caches..."
        sudo apt-get clean >/dev/null 2>&1 || true
        sudo apt-get autoremove -y >/dev/null 2>&1 || true

        log_info "Cleaning journal logs..."
        sudo journalctl --vacuum-time=1d >/dev/null 2>&1 || true

        log_info "Cleaning temporary files..."
        sudo rm -rf /tmp/* /var/tmp/* 2>/dev/null || true

        log_success "System cleanup completed!"

        echo ""
        echo "📊 Updated system status:"
        check_resources
    else
        log_info "Cleanup cancelled."
    fi

    echo ""
    echo "Press Enter to continue..."
    read
}

# Function for system monitoring
system_monitoring() {
    log_info "System Status & Monitoring Dashboard"
    echo ""

    # Check running deployments
    echo "🔍 Checking running deployments..."

    # Check emergency deployment
    if curl -s http://localhost:8003/api/health >/dev/null 2>&1; then
        echo "✅ Emergency Deployment: Running on port 8003"
    else
        echo "❌ Emergency Deployment: Not running"
    fi

    # Check hybrid router
    if curl -s http://localhost:8005/api/health >/dev/null 2>&1; then
        echo "✅ Hybrid Router: Running on port 8005"
    else
        echo "❌ Hybrid Router: Not running"
    fi

    # Check modern system
    if curl -s http://localhost:8002/api/health >/dev/null 2>&1; then
        echo "✅ Modern System: Running on port 8002"
    else
        echo "❌ Modern System: Not running"
    fi

    echo ""

    # System resources
    check_resources

    echo ""

    # Available monitoring scripts
    echo "🛠️  Available monitoring tools:"
    if [ -f "/home/nicktrevean/PROJECTS/CLAUDETECHMAP_EMERGENCY/scripts/monitor.sh" ]; then
        echo "• Emergency system: /home/nicktrevean/PROJECTS/CLAUDETECHMAP_EMERGENCY/scripts/monitor.sh"
    fi
    if [ -f "/home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID/scripts/monitor.sh" ]; then
        echo "• Hybrid system: /home/nicktrevean/PROJECTS/CLAUDETECHMAP_HYBRID/scripts/monitor.sh"
    fi

    echo ""
    echo "Press Enter to continue..."
    read
}

# Main deployment orchestration loop
main() {
    # Initial system check
    if ! check_resources; then
        log_error "System resource check failed. Please address issues before deployment."
        exit 1
    fi

    check_ports

    while true; do
        clear
        echo -e "${BLUE}🚀 CLAUDETECHMAP Deployment Orchestrator${NC}"
        echo -e "${BLUE}===========================================${NC}"

        show_menu

        echo -n "Select deployment strategy (0-8): "
        read -r choice

        case $choice in
            1)
                deploy_emergency
                ;;
            2)
                deploy_hybrid
                ;;
            3)
                log_info "Blue-Green Migration strategy selected"
                echo "This strategy requires:"
                echo "• 1-2 days implementation time"
                echo "• Shared database setup"
                echo "• Traffic switching mechanism"
                echo ""
                echo "Implementation details are in the deployment strategies document."
                echo "Would you like to see the details? (y/N): "
                read -r response
                if [[ "$response" =~ ^[Yy]$ ]]; then
                    if [ -f "/home/nicktrevean/PROJECTS/CLAUDETECHMAP_DEPLOYMENT_STRATEGIES.md" ]; then
                        less /home/nicktrevean/PROJECTS/CLAUDETECHMAP_DEPLOYMENT_STRATEGIES.md
                    fi
                fi
                echo "Press Enter to continue..."
                read
                ;;
            4)
                log_warning "Containerized deployment requires significant disk space cleanup first"
                echo "Current disk usage: $(df / | awk 'NR==2{print $5}')"
                echo ""
                echo "Recommend running option 7 (System Cleanup) first."
                echo "Press Enter to continue..."
                read
                ;;
            5)
                log_info "Progressive Rollout is implemented in the Hybrid Architecture (option 2)"
                echo "The hybrid system includes feature flags for progressive rollout."
                echo "Deploy the hybrid system first, then use feature flag management."
                echo "Press Enter to continue..."
                read
                ;;
            6)
                log_info "Resource-Optimized VM deployment"
                echo "This strategy focuses on maximum efficiency for the current VM setup."
                echo "Implementation details are in the deployment strategies document."
                echo "Press Enter to continue..."
                read
                ;;
            7)
                system_cleanup
                ;;
            8)
                system_monitoring
                ;;
            0)
                log_info "Exiting deployment orchestrator..."
                exit 0
                ;;
            *)
                log_error "Invalid selection. Please choose 0-8."
                sleep 2
                ;;
        esac
    done
}

# Check if running as root for system operations
if [[ $EUID -eq 0 ]]; then
    log_warning "Running as root. Some operations may behave differently."
fi

# Run main orchestrator
main