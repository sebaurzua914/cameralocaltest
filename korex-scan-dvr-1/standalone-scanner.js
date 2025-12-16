#!/usr/bin/env node

/**
 * Escáner DVR Standalone - No necesita servidor
 * Uso: node standalone-scanner.js [comando]
 */

const { exec } = require('child_process');
const net = require('net');
const os = require('os');

// Colores
const colors = {
    reset: '\x1b[0m',
    bright: '\x1b[1m',
    green: '\x1b[32m',
    yellow: '\x1b[33m',
    blue: '\x1b[34m',
    red: '\x1b[31m',
    cyan: '\x1b[36m'
};

// Puertos DVR
const DVR_PORTS = [80, 8000, 8080, 554, 37777, 34567, 9000, 5000];

// Obtener todas las interfaces
function getAllLocalIPRanges() {
    const interfaces = os.networkInterfaces();
    const ranges = [];
    
    for (let [ifaceName, iface] of Object.entries(interfaces)) {
        for (let config of iface) {
            if (config.family === 'IPv4' && !config.internal) {
                const ip = config.address;
                const subnet = ip.substring(0, ip.lastIndexOf('.'));
                const netmask = config.netmask;
                ranges.push({ 
                    interfaceName: ifaceName,
                    ip, 
                    subnet,
                    netmask
                });
            }
        }
    }
    
    return ranges;
}

// Ping IP
function pingIP(ip) {
    return new Promise((resolve) => {
        const isWindows = process.platform === 'win32';
        const pingCmd = isWindows ? `ping -n 1 -w 1000 ${ip}` : `ping -c 1 -W 1 ${ip}`;
        
        exec(pingCmd, (error) => {
            resolve(!error);
        });
    });
}

// Escanear puerto
function scanPort(ip, port, timeout = 2000) {
    return new Promise((resolve) => {
        const socket = new net.Socket();
        let isResolved = false;

        socket.setTimeout(timeout);
        
        socket.on('connect', () => {
            if (!isResolved) {
                isResolved = true;
                socket.destroy();
                resolve(true);
            }
        });

        socket.on('timeout', () => {
            if (!isResolved) {
                isResolved = true;
                socket.destroy();
                resolve(false);
            }
        });

        socket.on('error', () => {
            if (!isResolved) {
                isResolved = true;
                resolve(false);
            }
        });

        socket.connect(port, ip);
    });
}

// Determinar tipo de DVR
function getDVRType(openPorts) {
    if (openPorts.includes(8000)) return 'Posible Hikvision DVR';
    if (openPorts.includes(37777)) return 'Posible Dahua DVR';
    if (openPorts.includes(34567)) return 'Posible DVR genérico';
    if (openPorts.includes(554)) return 'Dispositivo con RTSP (cámara/DVR)';
    if (openPorts.includes(9000)) return 'Posible DVR/NVR';
    return 'Dispositivo de red';
}

// Comando: Ver interfaces
async function showInterfaces() {
    console.log(`${colors.cyan}🔍 Detectando interfaces de red...${colors.reset}\n`);
    
    const ranges = getAllLocalIPRanges();
    
    console.log(`${colors.bright}Total de interfaces detectadas: ${ranges.length}${colors.reset}\n`);
    
    ranges.forEach((iface, index) => {
        console.log(`${colors.green}${index + 1}. ${iface.interfaceName}${colors.reset}`);
        console.log(`   IP: ${iface.ip}`);
        console.log(`   Subred: ${iface.subnet}.x`);
        console.log(`   Máscara: ${iface.netmask}\n`);
    });
}

// Comando: Buscar DVR
async function findDVR(options = {}) {
    console.log(`${colors.cyan}📹 Buscando dispositivos DVR...${colors.reset}`);
    console.log(`${colors.yellow}Este proceso puede tomar varios minutos...${colors.reset}\n`);
    
    const ranges = getAllLocalIPRanges();
    
    if (ranges.length === 0) {
        console.error(`${colors.red}❌ No se detectaron interfaces de red${colors.reset}`);
        return;
    }
    
    const allDevices = [];
    const interfaceResults = [];
    let totalActiveIPs = 0;
    
    // Escanear cada interfaz
    for (const range of ranges) {
        const { subnet, interfaceName, ip } = range;
        console.log(`${colors.blue}Escaneando ${interfaceName} (${ip})...${colors.reset}`);
        
        const activeIPs = [];
        const devices = [];
        
        // Encontrar IPs activas
        const pingPromises = [];
        for (let i = 1; i <= 254; i++) {
            const ipToScan = `${subnet}.${i}`;
            pingPromises.push(
                pingIP(ipToScan).then(isActive => {
                    if (isActive) {
                        activeIPs.push(ipToScan);
                        process.stdout.write(`${colors.green}.${colors.reset}`);
                    } else {
                        process.stdout.write(`${colors.yellow}.${colors.reset}`);
                    }
                })
            );
        }
        
        await Promise.all(pingPromises);
        console.log(`\n  → ${activeIPs.length} IPs activas\n`);
        
        totalActiveIPs += activeIPs.length;
        
        // Escanear puertos de IPs activas
        for (const ipToScan of activeIPs) {
            process.stdout.write(`  Escaneando ${ipToScan}... `);
            
            const openPorts = [];
            const portPromises = DVR_PORTS.map(async (port) => {
                const isOpen = await scanPort(ipToScan, port, 1500);
                if (isOpen) openPorts.push(port);
            });
            
            await Promise.all(portPromises);
            
            if (openPorts.length > 0) {
                const isDVR = openPorts.some(port => [8000, 37777, 34567, 554].includes(port));
                
                const device = {
                    ip: ipToScan,
                    interface: interfaceName,
                    openPorts: openPorts.sort((a, b) => a - b),
                    isDVR,
                    probableType: getDVRType(openPorts)
                };
                
                devices.push(device);
                allDevices.push(device);
                
                console.log(`${isDVR ? colors.green + '✓ DVR!' : colors.blue + '✓'} ${colors.reset}`);
            } else {
                console.log(`${colors.yellow}✗${colors.reset}`);
            }
        }
        
        interfaceResults.push({
            interfaceName,
            localIP: ip,
            subnet: subnet,
            activeIPs: activeIPs.length,
            devicesFound: devices.length,
            dvrCount: devices.filter(d => d.isDVR).length
        });
        
        console.log('');
    }
    
    // Mostrar resultados
    const totalDVRs = allDevices.filter(d => d.isDVR).length;
    
    console.log(`${colors.bright}═══════════════════════════════════════${colors.reset}`);
    console.log(`${colors.bright}RESULTADOS${colors.reset}`);
    console.log(`${colors.bright}═══════════════════════════════════════${colors.reset}`);
    console.log(`Interfaces: ${ranges.length}`);
    console.log(`IPs activas: ${totalActiveIPs}`);
    console.log(`Dispositivos: ${allDevices.length}`);
    console.log(`${colors.green}${colors.bright}DVRs: ${totalDVRs}${colors.reset}\n`);
    
    // Resumen por interfaz
    if (interfaceResults.length > 0) {
        console.log(`${colors.blue}📊 Por Interfaz:${colors.reset}\n`);
        interfaceResults.forEach(iface => {
            const hasDVR = iface.dvrCount > 0;
            const color = hasDVR ? colors.green : colors.reset;
            console.log(`${color}${iface.interfaceName} (${iface.localIP})${colors.reset}`);
            console.log(`   IPs: ${iface.activeIPs} | Dispositivos: ${iface.devicesFound} | DVRs: ${iface.dvrCount}\n`);
        });
    }
    
    // DVRs encontrados
    const dvrs = allDevices.filter(d => d.isDVR);
    
    if (dvrs.length > 0) {
        console.log(`${colors.green}${colors.bright}📹 DVRs ENCONTRADOS:${colors.reset}\n`);
        
        dvrs.forEach((dvr, index) => {
            console.log(`${colors.green}${colors.bright}═══ DVR ${index + 1} ═══${colors.reset}`);
            console.log(`IP: ${colors.bright}${dvr.ip}${colors.reset}`);
            console.log(`Interfaz: ${dvr.interface}`);
            console.log(`Tipo: ${dvr.probableType}`);
            console.log(`Puertos: ${dvr.openPorts.join(', ')}`);
            console.log(`\n${colors.cyan}Acceso:${colors.reset}`);
            dvr.openPorts.forEach(port => {
                console.log(`  → http://${dvr.ip}:${port}`);
            });
            console.log('');
        });
        
        // JSON output
        if (options.json) {
            console.log(`${colors.blue}\n📄 JSON:${colors.reset}`);
            console.log(JSON.stringify(dvrs, null, 2));
        }
        
        // Guardar archivo
        if (options.output) {
            const fs = require('fs');
            const output = {
                timestamp: new Date().toISOString(),
                totalInterfaces: ranges.length,
                totalDVRs: dvrs.length,
                interfaceResults,
                dvrs
            };
            fs.writeFileSync(options.output, JSON.stringify(output, null, 2));
            console.log(`${colors.green}✅ Guardado en: ${options.output}${colors.reset}`);
        }
    } else {
        console.log(`${colors.yellow}⚠️  No se encontraron DVRs${colors.reset}\n`);
        
        // Otros dispositivos
        const otros = allDevices.filter(d => !d.isDVR);
        if (otros.length > 0) {
            console.log(`${colors.blue}🖥️  Otros (${otros.length}):${colors.reset}\n`);
            otros.forEach((device, index) => {
                console.log(`${index + 1}. ${device.ip} - ${device.interface}`);
                console.log(`   Puertos: ${device.openPorts.join(', ')}\n`);
            });
        }
    }
}

// Comando: Escanear IP
async function scanIP(ip) {
    if (!ip) {
        console.error(`${colors.red}❌ Proporciona una IP${colors.reset}`);
        console.log(`Uso: node standalone-scanner.js scan-ip 192.168.1.100`);
        return;
    }
    
    console.log(`${colors.cyan}🔍 Escaneando ${ip}...${colors.reset}\n`);
    
    const openPorts = [];
    const portPromises = DVR_PORTS.map(async (port) => {
        process.stdout.write(`Puerto ${port}... `);
        const isOpen = await scanPort(ip, port);
        if (isOpen) {
            openPorts.push(port);
            console.log(`${colors.green}✓${colors.reset}`);
        } else {
            console.log(`${colors.yellow}✗${colors.reset}`);
        }
    });
    
    await Promise.all(portPromises);
    
    const isDVR = openPorts.some(port => [8000, 37777, 34567, 554].includes(port));
    const titleColor = isDVR ? colors.green : colors.blue;
    
    console.log(`\n${titleColor}${colors.bright}═══════════════════════════════════════${colors.reset}`);
    console.log(`${titleColor}${isDVR ? '📹 DVR DETECTADO' : '🖥️  DISPOSITIVO'}${colors.reset}`);
    console.log(`${titleColor}${colors.bright}═══════════════════════════════════════${colors.reset}`);
    console.log(`IP: ${colors.bright}${ip}${colors.reset}`);
    console.log(`Tipo: ${getDVRType(openPorts)}`);
    console.log(`Puertos: ${openPorts.length > 0 ? openPorts.join(', ') : 'Ninguno'}\n`);
    
    if (isDVR && openPorts.length > 0) {
        console.log(`${colors.cyan}Acceso:${colors.reset}`);
        openPorts.forEach(port => {
            console.log(`  → http://${ip}:${port}`);
        });
    }
}

// Ayuda
function showHelp() {
    console.log(`
${colors.bright}🔍 Escáner DVR Standalone${colors.reset}

${colors.cyan}COMANDOS:${colors.reset}

  ${colors.green}interfaces${colors.reset}       Ver interfaces de red
  ${colors.green}find${colors.reset}             Buscar DVRs (puede tomar varios minutos)
  ${colors.green}scan-ip <ip>${colors.reset}    Escanear IP específica
  ${colors.green}help${colors.reset}             Ayuda

${colors.cyan}OPCIONES:${colors.reset}

  ${colors.yellow}--json${colors.reset}          Salida JSON
  ${colors.yellow}--output <file>${colors.reset} Guardar en archivo

${colors.cyan}EJEMPLOS:${colors.reset}

  node standalone-scanner.js interfaces
  node standalone-scanner.js find
  node standalone-scanner.js find --output resultados.json
  node standalone-scanner.js scan-ip 192.168.1.100

${colors.yellow}NOTA:${colors.reset} Este script NO necesita servidor, funciona directamente.
`);
}

// Main
async function main() {
    const args = process.argv.slice(2);
    const command = args[0];
    
    const options = {
        json: args.includes('--json'),
        output: args.includes('--output') ? args[args.indexOf('--output') + 1] : null
    };
    
    console.log(`${colors.cyan}${colors.bright}═══════════════════════════════════════${colors.reset}`);
    console.log(`${colors.cyan}${colors.bright}    ESCÁNER DVR STANDALONE${colors.reset}`);
    console.log(`${colors.cyan}${colors.bright}═══════════════════════════════════════${colors.reset}\n`);
    
    switch (command) {
        case 'interfaces':
        case 'i':
            await showInterfaces();
            break;
            
        case 'find':
        case 'f':
        case 'dvr':
            await findDVR(options);
            break;
            
        case 'scan-ip':
        case 'ip':
            await scanIP(args[1]);
            break;
            
        case 'help':
        case 'h':
        case '--help':
        case '-h':
        default:
            showHelp();
            break;
    }
}

if (require.main === module) {
    main().catch(err => {
        console.error(`${colors.red}Error: ${err.message}${colors.reset}`);
        process.exit(1);
    });
}
