#!/bin/bash
# network_setup.sh
# Script para configurar red estática y resolver problemas de IPs dinámicas

set -e

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

error() {
    echo -e "${RED}[ERROR] $1${NC}"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING] $1${NC}"
}

info() {
    echo -e "${BLUE}[INFO] $1${NC}"
}

# Función para detectar el sistema operativo
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        if [ -f /etc/debian_version ]; then
            echo "debian"
        elif [ -f /etc/redhat-release ]; then
            echo "redhat"
        else
            echo "linux"
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        echo "macos"
    else
        echo "unknown"
    fi
}

# Función para obtener la interfaz de red principal
get_primary_interface() {
    if command -v ip >/dev/null 2>&1; then
        ip route | grep default | awk '{print $5}' | head -n1
    else
        route -n get default | grep interface | awk '{print $2}'
    fi
}

# Función para obtener información de red actual
get_network_info() {
    local interface=$1
    
    if command -v ip >/dev/null 2>&1; then
        # Linux con iproute2
        local ip_addr=$(ip addr show $interface | grep "inet " | awk '{print $2}' | cut -d/ -f1)
        local gateway=$(ip route | grep default | awk '{print $3}')
        local netmask=$(ip addr show $interface | grep "inet " | awk '{print $2}' | cut -d/ -f2)
    else
        # Fallback para sistemas más antiguos
        local ip_addr=$(ifconfig $interface | grep "inet " | awk '{print $2}')
        local gateway=$(route -n get default | grep gateway | awk '{print $2}')
        local netmask="24"  # Asumir /24 por defecto
    fi
    
    echo "$ip_addr,$gateway,$netmask"
}

# Función para configurar IP estática en Debian/Ubuntu
configure_static_debian() {
    local interface=$1
    local static_ip=$2
    local gateway=$3
    local netmask=$4
    local dns1=${5:-8.8.8.8}
    local dns2=${6:-8.8.4.4}
    
    log "Configurando IP estática en Debian/Ubuntu..."
    
    # Backup de configuración actual
    sudo cp /etc/dhcpcd.conf /etc/dhcpcd.conf.backup.$(date +%Y%m%d_%H%M%S) 2>/dev/null || true
    
    # Configurar dhcpcd (Raspberry Pi OS)
    if [ -f /etc/dhcpcd.conf ]; then
        log "Configurando dhcpcd.conf..."
        
        # Remover configuración existente para esta interfaz
        sudo sed -i "/^interface $interface/,/^$/d" /etc/dhcpcd.conf
        
        # Agregar nueva configuración
        cat << EOF | sudo tee -a /etc/dhcpcd.conf
# Configuración estática para $interface - Renni
interface $interface
static ip_address=$static_ip/$netmask
static routers=$gateway
static domain_name_servers=$dns1 $dns2
EOF
    fi
    
    # También configurar netplan si existe (Ubuntu 18+)
    if [ -d /etc/netplan ]; then
        log "Configurando netplan..."
        
        cat << EOF | sudo tee /etc/netplan/01-renni-static.yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    $interface:
      dhcp4: false
      addresses:
        - $static_ip/$netmask
      gateway4: $gateway
      nameservers:
        addresses: [$dns1, $dns2]
EOF
        
        sudo netplan apply
    fi
}

# Función para configurar reserva DHCP
configure_dhcp_reservation() {
    local mac_address=$1
    local desired_ip=$2
    local router_ip=$3
    
    log "Configurando reserva DHCP..."
    
    info "Para configurar reserva DHCP en tu router:"
    info "1. Accede a la interfaz web del router: http://$router_ip"
    info "2. Busca la sección 'DHCP Reservation' o 'Reserva DHCP'"
    info "3. Agrega una nueva reserva:"
    info "   - MAC Address: $mac_address"
    info "   - IP Address: $desired_ip"
    info "   - Description: Renni Camera System"
    info "4. Guarda y reinicia el router si es necesario"
    
    # Crear archivo de configuración para referencia
    cat << EOF > dhcp_reservation_info.txt
# Información de Reserva DHCP - Sistema Renni
# Fecha: $(date)

Router IP: $router_ip
MAC Address: $mac_address
IP Reservada: $desired_ip
Descripción: Renni Camera System

Pasos para configurar en router:
1. Acceder a http://$router_ip
2. Ir a DHCP Settings > DHCP Reservation
3. Agregar nueva reserva con los datos de arriba
4. Guardar configuración
EOF
    
    log "Información guardada en dhcp_reservation_info.txt"
}

# Función para configurar cámaras con IP estática
configure_camera_static_ip() {
    local camera_ip=$1
    local new_ip=$2
    local username=${3:-admin}
    local password=${4:-admin}
    
    log "Configurando IP estática en cámara $camera_ip..."
    
    # Intentar configurar vía ONVIF (si está disponible)
    if command -v curl >/dev/null 2>&1; then
        # Crear solicitud SOAP para configurar IP
        local soap_request="<?xml version=\"1.0\" encoding=\"UTF-8\"?>
<soap:Envelope xmlns:soap=\"http://www.w3.org/2003/05/soap-envelope\" 
               xmlns:tds=\"http://www.onvif.org/ver10/device/wsdl\">
    <soap:Header/>
    <soap:Body>
        <tds:SetNetworkInterfaces>
            <tds:InterfaceToken>eth0</tds:InterfaceToken>
            <tds:NetworkInterface>
                <tt:Enabled>true</tt:Enabled>
                <tt:IPv4>
                    <tt:Enabled>true</tt:Enabled>
                    <tt:Config>
                        <tt:DHCP>false</tt:DHCP>
                        <tt:Manual>
                            <tt:Address>$new_ip</tt:Address>
                            <tt:PrefixLength>24</tt:PrefixLength>
                        </tt:Manual>
                    </tt:Config>
                </tt:IPv4>
            </tds:NetworkInterface>
        </tds:SetNetworkInterfaces>
    </soap:Body>
</soap:Envelope>"
        
        # Intentar enviar solicitud ONVIF
        curl -s --connect-timeout 10 \
             --user "$username:$password" \
             -H "Content-Type: application/soap+xml" \
             -H "SOAPAction: \"http://www.onvif.org/ver10/device/wsdl/SetNetworkInterfaces\"" \
             -d "$soap_request" \
             "http://$camera_ip/onvif/device_service" > /dev/null 2>&1
        
        if [ $? -eq 0 ]; then
            log "✓ Configuración ONVIF enviada a cámara $camera_ip"
        else
            warning "No se pudo configurar vía ONVIF, configuración manual requerida"
        fi
    fi
    
    # Crear instrucciones manuales
    cat << EOF > camera_config_${camera_ip//\./_}.txt
# Configuración Manual de Cámara IP
# Cámara: $camera_ip -> $new_ip
# Fecha: $(date)

Pasos para configurar manualmente:
1. Acceder a la interfaz web: http://$camera_ip
2. Usuario: $username, Contraseña: $password
3. Ir a Network Settings / Configuración de Red
4. Cambiar de DHCP a Static IP / IP Estática
5. Configurar:
   - IP Address: $new_ip
   - Subnet Mask: 255.255.255.0
   - Gateway: $(ip route | grep default | awk '{print $3}')
   - DNS: 8.8.8.8, 8.8.4.4
6. Aplicar cambios y reiniciar cámara
7. Verificar conectividad en nueva IP

Comando de prueba:
ping $new_ip
EOF
    
    log "Instrucciones guardadas en camera_config_${camera_ip//\./_}.txt"
}

# Función para escanear y mapear cámaras
scan_and_map_cameras() {
    log "Escaneando red en busca de cámaras..."
    
    # Usar el script de descubrimiento si está disponible
    if [ -f "deployment/network_discovery.py" ]; then
        python3 deployment/network_discovery.py --method all --save
        
        if [ -f "discovered_cameras.json" ]; then
            log "Cámaras descubiertas guardadas en discovered_cameras.json"
            
            # Mostrar resumen
            python3 -c "
import json
with open('discovered_cameras.json', 'r') as f:
    cameras = json.load(f)
print(f'Cámaras encontradas: {len(cameras)}')
for i, cam in enumerate(cameras, 1):
    print(f'{i}. IP: {cam[\"ip\"]} - MAC: {cam.get(\"mac\", \"N/A\")} - Método: {cam.get(\"method\", \"N/A\")}')
"
        fi
    else
        # Escaneo básico con nmap si está disponible
        if command -v nmap >/dev/null 2>&1; then
            local network=$(ip route | grep "$(get_primary_interface)" | grep -E "192\.168\.|10\.|172\." | head -1 | awk '{print $1}')
            log "Escaneando red $network..."
            nmap -p 554,8554,80,8080 --open $network | grep -E "Nmap scan report|554|8554" | grep -B1 "554\|8554"
        else
            warning "nmap no disponible, instalar para escaneo automático"
        fi
    fi
}

# Función para crear configuración de red robusta
create_network_config() {
    local config_file="network_config.json"
    
    log "Creando configuración de red..."
    
    # Obtener información actual
    local interface=$(get_primary_interface)
    local network_info=$(get_network_info $interface)
    local current_ip=$(echo $network_info | cut -d, -f1)
    local gateway=$(echo $network_info | cut -d, -f2)
    local netmask=$(echo $network_info | cut -d, -f3)
    
    # Obtener MAC address
    local mac_address
    if command -v ip >/dev/null 2>&1; then
        mac_address=$(ip link show $interface | grep ether | awk '{print $2}')
    else
        mac_address=$(ifconfig $interface | grep ether | awk '{print $2}')
    fi
    
    cat << EOF > $config_file
{
  "network_config": {
    "timestamp": "$(date -Iseconds)",
    "interface": "$interface",
    "current_ip": "$current_ip",
    "gateway": "$gateway",
    "netmask": "$netmask",
    "mac_address": "$mac_address",
    "dns_servers": ["8.8.8.8", "8.8.4.4"]
  },
  "recommended_static_ip": "$current_ip",
  "backup_config_created": true
}
EOF
    
    log "Configuración guardada en $config_file"
}

# Función principal de configuración
main_setup() {
    local action=${1:-"scan"}
    
    case $action in
        "scan")
            log "=== Escaneo de Red y Cámaras ==="
            scan_and_map_cameras
            create_network_config
            ;;
        "static")
            local static_ip=$2
            local interface=$(get_primary_interface)
            local network_info=$(get_network_info $interface)
            local gateway=$(echo $network_info | cut -d, -f2)
            
            if [ -z "$static_ip" ]; then
                error "IP estática requerida. Uso: $0 static <IP>"
            fi
            
            log "=== Configuración de IP Estática ==="
            configure_static_debian $interface $static_ip $gateway 24
            log "Configuración completada. Reinicia el sistema para aplicar cambios."
            ;;
        "dhcp-reserve")
            local desired_ip=$2
            local interface=$(get_primary_interface)
            local network_info=$(get_network_info $interface)
            local gateway=$(echo $network_info | cut -d, -f2)
            local mac_address
            
            if command -v ip >/dev/null 2>&1; then
                mac_address=$(ip link show $interface | grep ether | awk '{print $2}')
            else
                mac_address=$(ifconfig $interface | grep ether | awk '{print $2}')
            fi
            
            if [ -z "$desired_ip" ]; then
                error "IP deseada requerida. Uso: $0 dhcp-reserve <IP>"
            fi
            
            log "=== Configuración de Reserva DHCP ==="
            configure_dhcp_reservation $mac_address $desired_ip $gateway
            ;;
        "camera-static")
            local camera_ip=$2
            local new_ip=$3
            local username=${4:-admin}
            local password=${5:-admin}
            
            if [ -z "$camera_ip" ] || [ -z "$new_ip" ]; then
                error "IPs requeridas. Uso: $0 camera-static <IP_actual> <IP_nueva> [usuario] [contraseña]"
            fi
            
            log "=== Configuración de Cámara IP Estática ==="
            configure_camera_static_ip $camera_ip $new_ip $username $password
            ;;
        "full-setup")
            log "=== Configuración Completa de Red ==="
            scan_and_map_cameras
            create_network_config
            
            # Sugerir configuración basada en el escaneo
            info "Configuración completa realizada."
            info "Revisa los archivos generados para configurar IPs estáticas."
            info "Ejecuta '$0 static <IP>' para configurar IP estática del sistema."
            ;;
        *)
            echo "Uso: $0 {scan|static|dhcp-reserve|camera-static|full-setup}"
            echo ""
            echo "Comandos:"
            echo "  scan                           - Escanear red y detectar cámaras"
            echo "  static <IP>                    - Configurar IP estática del sistema"
            echo "  dhcp-reserve <IP>              - Crear reserva DHCP"
            echo "  camera-static <IP_old> <IP_new> - Configurar IP estática de cámara"
            echo "  full-setup                     - Configuración completa"
            echo ""
            echo "Ejemplos:"
            echo "  $0 scan"
            echo "  $0 static 192.168.1.100"
            echo "  $0 dhcp-reserve 192.168.1.100"
            echo "  $0 camera-static 192.168.1.200 192.168.1.201"
            exit 1
            ;;
    esac
}

# Verificar permisos
if [[ $EUID -ne 0 ]] && [[ "$1" == "static" ]]; then
    error "Se requieren permisos de root para configurar IP estática. Usa sudo."
fi

# Instalar dependencias si es necesario
install_dependencies() {
    log "Verificando dependencias..."
    
    # Instalar herramientas de red básicas
    if ! command -v nmap >/dev/null 2>&1; then
        log "Instalando nmap..."
        if [ "$(detect_os)" = "debian" ]; then
            sudo apt update && sudo apt install -y nmap
        fi
    fi
    
    # Instalar Python dependencies para network discovery
    if [ -f "deployment/network_discovery.py" ]; then
        pip3 install -q netifaces python-nmap zeroconf requests 2>/dev/null || true
    fi
}

# Instalar dependencias al inicio
install_dependencies

# Ejecutar función principal
main_setup "$@"
