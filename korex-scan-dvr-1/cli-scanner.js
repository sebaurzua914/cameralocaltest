#!/usr/bin/env node

/**
 * CLI para Escáner de DVR
 * Uso: node cli-scanner.js [comando] [opciones]
 */

const http = require('http');

const API_URL = 'http://localhost:3000';

// Colores para la terminal
const colors = {
    reset: '\x1b[0m',
    bright: '\x1b[1m',
    green: '\x1b[32m',
    yellow: '\x1b[33m',
    blue: '\x1b[34m',
    red: '\x1b[31m',
    cyan: '\x1b[36m'
};

// Función para hacer requests HTTP
function makeRequest(path) {
    return new Promise((resolve, reject) => {
        const url = `${API_URL}${path}`;
        http.get(url, (res) => {
            let data = '';
            res.on('data', (chunk) => data += chunk);
            res.on('end', () => {
                try {
                    resolve(JSON.parse(data));
                } catch (e) {
                    reject(new Error('Error al parsear respuesta'));
                }
            });
        }).on('error', reject);
    });
}

// Función para hacer POST requests
function makePostRequest(path, body) {
    return new Promise((resolve, reject) => {
        const url = new URL(path, API_URL);
        const options = {
            hostname: url.hostname,
            port: url.port || 3000,
            path: url.pathname,
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(JSON.stringify(body))
            }
        };

        const req = http.request(options, (res) => {
            let data = '';
            res.on('data', (chunk) => data += chunk);
            res.on('end', () => {
                try {
                    resolve(JSON.parse(data));
                } catch (e) {
                    reject(new Error('Error al parsear respuesta'));
                }
            });
        });

        req.on('error', reject);
        req.write(JSON.stringify(body));
        req.end();
    });
}

// Comando: Ver interfaces
async function showInterfaces() {
    console.log(`${colors.cyan}🔍 Detectando interfaces de red...${colors.reset}\n`);
    
    try {
        const data = await makeRequest('/api/network-interfaces');
        
        console.log(`${colors.bright}Total de interfaces detectadas: ${data.totalInterfaces}${colors.reset}\n`);
        
        data.interfaces.forEach((iface, index) => {
            console.log(`${colors.green}${index + 1}. ${iface.interfaceName}${colors.reset}`);
            console.log(`   IP: ${iface.ip}`);
            console.log(`   Subred: ${iface.subnet}.x`);
            console.log(`   Máscara: ${iface.netmask}\n`);
        });
    } catch (error) {
        console.error(`${colors.red}❌ Error: ${error.message}${colors.reset}`);
        console.log(`${colors.yellow}Asegúrate de que el servidor esté ejecutándose: npm start${colors.reset}`);
    }
}

// Comando: Escanear red
async function scanNetwork() {
    console.log(`${colors.cyan}🔍 Escaneando todas las interfaces de red...${colors.reset}`);
    console.log(`${colors.yellow}Esto puede tomar varios minutos...${colors.reset}\n`);
    
    try {
        const data = await makeRequest('/api/scan-network');
        
        console.log(`${colors.bright}═══════════════════════════════════════${colors.reset}`);
        console.log(`${colors.bright}RESUMEN DEL ESCANEO${colors.reset}`);
        console.log(`${colors.bright}═══════════════════════════════════════${colors.reset}`);
        console.log(`Interfaces escaneadas: ${data.totalInterfaces}`);
        console.log(`Total IPs activas: ${data.totalActiveIPs}\n`);
        
        data.interfaces.forEach((iface, index) => {
            console.log(`${colors.green}${index + 1}. ${iface.interfaceName} (${iface.localIP})${colors.reset}`);
            console.log(`   Subred: ${iface.subnet}.x`);
            console.log(`   IPs activas: ${iface.activeIPs.length}`);
            
            if (iface.activeIPs.length > 0) {
                console.log(`   Dispositivos: ${iface.activeIPs.join(', ')}`);
            }
            console.log('');
        });
    } catch (error) {
        console.error(`${colors.red}❌ Error: ${error.message}${colors.reset}`);
    }
}

// Comando: Buscar DVR
async function findDVR(options = {}) {
    console.log(`${colors.cyan}📹 Buscando dispositivos DVR en todas las interfaces...${colors.reset}`);
    console.log(`${colors.yellow}Este proceso puede tomar varios minutos...${colors.reset}\n`);
    
    try {
        const data = await makeRequest('/api/find-dvr');
        
        console.log(`${colors.bright}═══════════════════════════════════════${colors.reset}`);
        console.log(`${colors.bright}RESULTADOS DE BÚSQUEDA DE DVR${colors.reset}`);
        console.log(`${colors.bright}═══════════════════════════════════════${colors.reset}`);
        console.log(`Interfaces escaneadas: ${data.totalInterfaces}`);
        console.log(`IPs activas: ${data.totalActiveIPs}`);
        console.log(`Dispositivos con puertos abiertos: ${data.devicesWithOpenPorts}`);
        console.log(`${colors.green}${colors.bright}DVRs detectados: ${data.totalDVRsFound}${colors.reset}\n`);
        
        // Mostrar resumen por interfaz
        if (data.interfaceResults && data.interfaceResults.length > 0) {
            console.log(`${colors.blue}📊 Resumen por Interfaz:${colors.reset}\n`);
            data.interfaceResults.forEach(iface => {
                const hasDVR = iface.dvrCount > 0;
                const color = hasDVR ? colors.green : colors.reset;
                console.log(`${color}${iface.interfaceName} (${iface.localIP})${colors.reset}`);
                console.log(`   IPs activas: ${iface.activeIPs}`);
                console.log(`   Dispositivos: ${iface.devicesFound}`);
                console.log(`   DVRs: ${color}${iface.dvrCount}${colors.reset}\n`);
            });
        }
        
        // Filtrar y mostrar DVRs
        const dvrs = data.devices.filter(d => d.isDVR);
        
        if (dvrs.length > 0) {
            console.log(`${colors.green}${colors.bright}📹 DVRs ENCONTRADOS:${colors.reset}\n`);
            
            dvrs.forEach((dvr, index) => {
                console.log(`${colors.green}${colors.bright}═══ DVR ${index + 1} ═══${colors.reset}`);
                console.log(`IP: ${colors.bright}${dvr.ip}${colors.reset}`);
                console.log(`Interfaz: ${dvr.interface}`);
                console.log(`Tipo: ${dvr.probableType}`);
                console.log(`Puertos abiertos: ${dvr.openPorts.join(', ')}`);
                console.log(`\n${colors.cyan}Enlaces de acceso:${colors.reset}`);
                dvr.openPorts.forEach(port => {
                    console.log(`  → http://${dvr.ip}:${port}`);
                });
                console.log('');
            });
            
            // Modo JSON
            if (options.json) {
                console.log(`${colors.blue}\n📄 Salida JSON:${colors.reset}`);
                console.log(JSON.stringify(dvrs, null, 2));
            }
            
            // Guardar en archivo
            if (options.output) {
                const fs = require('fs');
                const output = {
                    timestamp: new Date().toISOString(),
                    totalDVRs: dvrs.length,
                    dvrs: dvrs
                };
                fs.writeFileSync(options.output, JSON.stringify(output, null, 2));
                console.log(`${colors.green}✅ Resultados guardados en: ${options.output}${colors.reset}`);
            }
        } else {
            console.log(`${colors.yellow}⚠️  No se encontraron dispositivos DVR en ninguna interfaz.${colors.reset}\n`);
            
            // Mostrar otros dispositivos
            const otrosDispositivos = data.devices.filter(d => !d.isDVR);
            if (otrosDispositivos.length > 0) {
                console.log(`${colors.blue}🖥️  Otros dispositivos encontrados (${otrosDispositivos.length}):${colors.reset}\n`);
                otrosDispositivos.forEach((device, index) => {
                    console.log(`${index + 1}. ${device.ip} (${device.interface})`);
                    console.log(`   Puertos: ${device.openPorts.join(', ')}\n`);
                });
            }
        }
    } catch (error) {
        console.error(`${colors.red}❌ Error: ${error.message}${colors.reset}`);
    }
}

// Comando: Escanear IP específica
async function scanIP(ip) {
    if (!ip) {
        console.error(`${colors.red}❌ Debes proporcionar una IP para escanear${colors.reset}`);
        console.log(`Uso: node cli-scanner.js scan-ip 192.168.1.100`);
        return;
    }
    
    console.log(`${colors.cyan}🔍 Escaneando puertos de ${ip}...${colors.reset}\n`);
    
    try {
        const data = await makePostRequest('/api/scan-ports', { ip });
        
        const isDVR = data.isDVR;
        const titleColor = isDVR ? colors.green : colors.blue;
        
        console.log(`${titleColor}${colors.bright}═══════════════════════════════════════${colors.reset}`);
        console.log(`${titleColor}${isDVR ? '📹 DVR DETECTADO' : '🖥️  DISPOSITIVO DE RED'}${colors.reset}`);
        console.log(`${titleColor}${colors.bright}═══════════════════════════════════════${colors.reset}`);
        console.log(`IP: ${colors.bright}${data.ip}${colors.reset}`);
        
        if (data.probableType) {
            console.log(`Tipo: ${data.probableType}`);
        }
        
        console.log(`Puertos abiertos: ${data.openPorts.length > 0 ? data.openPorts.join(', ') : 'Ninguno'}\n`);
        
        if (isDVR && data.openPorts.length > 0) {
            console.log(`${colors.cyan}Enlaces de acceso:${colors.reset}`);
            data.openPorts.forEach(port => {
                console.log(`  → http://${data.ip}:${port}`);
            });
        }
    } catch (error) {
        console.error(`${colors.red}❌ Error: ${error.message}${colors.reset}`);
    }
}

// Mostrar ayuda
function showHelp() {
    console.log(`
${colors.bright}🔍 CLI para Escáner de DVR${colors.reset}

${colors.cyan}COMANDOS DISPONIBLES:${colors.reset}

  ${colors.green}interfaces${colors.reset}              Ver todas las interfaces de red detectadas
  ${colors.green}scan${colors.reset}                   Escanear todas las redes y ver IPs activas
  ${colors.green}find${colors.reset}                   Buscar dispositivos DVR en todas las interfaces
  ${colors.green}scan-ip <ip>${colors.reset}          Escanear puertos de una IP específica
  ${colors.green}help${colors.reset}                   Mostrar esta ayuda

${colors.cyan}OPCIONES:${colors.reset}

  ${colors.yellow}--json${colors.reset}                 Mostrar salida en formato JSON
  ${colors.yellow}--output <archivo>${colors.reset}    Guardar resultados en archivo

${colors.cyan}EJEMPLOS:${colors.reset}

  node cli-scanner.js interfaces
  node cli-scanner.js scan
  node cli-scanner.js find
  node cli-scanner.js find --json
  node cli-scanner.js find --output dvr-results.json
  node cli-scanner.js scan-ip 192.168.1.100

${colors.yellow}NOTA:${colors.reset} Asegúrate de que el servidor esté ejecutándose:
      ${colors.bright}npm start${colors.reset} (en otra terminal)
      o usa el modo standalone: ${colors.bright}node standalone-scanner.js${colors.reset}
`);
}

// Main
async function main() {
    const args = process.argv.slice(2);
    const command = args[0];
    
    // Parsear opciones
    const options = {
        json: args.includes('--json'),
        output: args.includes('--output') ? args[args.indexOf('--output') + 1] : null
    };
    
    switch (command) {
        case 'interfaces':
        case 'i':
            await showInterfaces();
            break;
            
        case 'scan':
        case 's':
            await scanNetwork();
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
            showHelp();
            break;
            
        default:
            console.log(`${colors.red}❌ Comando desconocido: ${command}${colors.reset}\n`);
            showHelp();
            break;
    }
}

// Ejecutar si es llamado directamente
if (require.main === module) {
    main().catch(err => {
        console.error(`${colors.red}Error fatal: ${err.message}${colors.reset}`);
        process.exit(1);
    });
}

module.exports = { showInterfaces, scanNetwork, findDVR, scanIP };
