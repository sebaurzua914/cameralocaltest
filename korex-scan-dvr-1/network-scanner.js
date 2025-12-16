const express = require('express');
const { exec } = require('child_process');
const net = require('net');
const os = require('os');
const cors = require('cors');

const app = express();
app.use(cors());
app.use(express.json());

// Función para obtener TODOS los rangos de IP de todas las interfaces de red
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

// Función para obtener el rango de IP principal (para compatibilidad)
function getLocalIPRange() {
    const ranges = getAllLocalIPRanges();
    return ranges.length > 0 ? ranges[0] : null;
}

// Función para verificar si una IP está activa
function pingIP(ip) {
    return new Promise((resolve) => {
        const isWindows = process.platform === 'win32';
        const pingCmd = isWindows ? `ping -n 1 -w 1000 ${ip}` : `ping -c 1 -W 1 ${ip}`;
        
        exec(pingCmd, (error) => {
            resolve(!error);
        });
    });
}

// Función para escanear un puerto específico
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

// Puertos comunes de DVR/NVR
const DVR_PORTS = [
    80,    // HTTP
    8000,  // Puerto común de DVR Hikvision
    8080,  // HTTP alternativo
    554,   // RTSP
    37777, // Puerto común de DVR Dahua
    34567, // Puerto común de varios DVR
    9000,  // Puerto común de DVR
    5000,  // Puerto común de Synology/DVR
];

// Endpoint para listar todas las interfaces de red
app.get('/api/network-interfaces', (req, res) => {
    const ranges = getAllLocalIPRanges();
    res.json({
        totalInterfaces: ranges.length,
        interfaces: ranges
    });
});

// Endpoint para escanear la red
app.get('/api/scan-network', async (req, res) => {
    const ranges = getAllLocalIPRanges();
    if (ranges.length === 0) {
        return res.status(500).json({ error: 'No se pudieron detectar interfaces de red' });
    }

    const allActiveIPs = [];
    const scanResults = [];

    // Escanear CADA interfaz de red
    for (const range of ranges) {
        const { subnet, interfaceName, ip } = range;
        const activeIPs = [];

        console.log(`Escaneando interfaz ${interfaceName} (${ip}) - Subred: ${subnet}.x`);

        // Escanear IPs de 1 a 254
        const scanPromises = [];
        for (let i = 1; i <= 254; i++) {
            const ipToScan = `${subnet}.${i}`;
            scanPromises.push(
                pingIP(ipToScan).then(isActive => {
                    if (isActive) {
                        activeIPs.push(ipToScan);
                        allActiveIPs.push(ipToScan);
                    }
                })
            );
        }

        await Promise.all(scanPromises);
        
        scanResults.push({
            interfaceName,
            localIP: ip,
            subnet: subnet,
            activeIPs: activeIPs.sort((a, b) => {
                const aNum = parseInt(a.split('.')[3]);
                const bNum = parseInt(b.split('.')[3]);
                return aNum - bNum;
            })
        });
    }

    res.json({
        totalInterfaces: ranges.length,
        interfaces: scanResults,
        totalActiveIPs: allActiveIPs.length,
        allActiveIPs: [...new Set(allActiveIPs)].sort()
    });
});

// Endpoint para escanear puertos de una IP específica
app.post('/api/scan-ports', async (req, res) => {
    const { ip, ports } = req.body;
    
    if (!ip) {
        return res.status(400).json({ error: 'IP es requerida' });
    }

    const portsToScan = ports || DVR_PORTS;
    const openPorts = [];

    const portPromises = portsToScan.map(async (port) => {
        const isOpen = await scanPort(ip, port);
        if (isOpen) {
            openPorts.push(port);
        }
    });

    await Promise.all(portPromises);

    // Determinar si probablemente es un DVR
    const isDVR = openPorts.some(port => 
        [8000, 37777, 34567, 554].includes(port)
    );

    res.json({
        ip,
        openPorts: openPorts.sort((a, b) => a - b),
        isDVR,
        probableType: getDVRType(openPorts)
    });
});

// Endpoint para escanear toda la red y encontrar DVRs
app.get('/api/find-dvr', async (req, res) => {
    const ranges = getAllLocalIPRanges();
    if (ranges.length === 0) {
        return res.status(500).json({ error: 'No se pudieron detectar interfaces de red' });
    }

    const allDevices = [];
    const allActiveIPs = [];
    const interfaceResults = [];

    // Escanear CADA interfaz de red
    for (const range of ranges) {
        const { subnet, interfaceName, ip } = range;
        const activeIPs = [];
        const devices = [];

        console.log(`Buscando DVR en interfaz ${interfaceName} (${ip}) - Subred: ${subnet}.x`);

        // Primero encontrar IPs activas
        const pingPromises = [];
        for (let i = 1; i <= 254; i++) {
            const ipToScan = `${subnet}.${i}`;
            pingPromises.push(
                pingIP(ipToScan).then(isActive => {
                    if (isActive) {
                        activeIPs.push(ipToScan);
                        allActiveIPs.push(ipToScan);
                    }
                })
            );
        }

        await Promise.all(pingPromises);

        // Luego escanear puertos de las IPs activas
        for (const ipToScan of activeIPs) {
            const openPorts = [];
            
            const portPromises = DVR_PORTS.map(async (port) => {
                const isOpen = await scanPort(ipToScan, port, 1500);
                if (isOpen) {
                    openPorts.push(port);
                }
            });

            await Promise.all(portPromises);

            if (openPorts.length > 0) {
                const isDVR = openPorts.some(port => 
                    [8000, 37777, 34567, 554].includes(port)
                );

                const device = {
                    ip: ipToScan,
                    openPorts: openPorts.sort((a, b) => a - b),
                    isDVR,
                    probableType: getDVRType(openPorts),
                    interface: interfaceName
                };

                devices.push(device);
                allDevices.push(device);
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
    }

    res.json({
        totalInterfaces: ranges.length,
        interfaceResults: interfaceResults,
        totalActiveIPs: [...new Set(allActiveIPs)].length,
        devicesWithOpenPorts: allDevices.length,
        totalDVRsFound: allDevices.filter(d => d.isDVR).length,
        devices: allDevices.sort((a, b) => b.isDVR - a.isDVR)
    });
});

function getDVRType(openPorts) {
    if (openPorts.includes(8000)) return 'Posible Hikvision DVR';
    if (openPorts.includes(37777)) return 'Posible Dahua DVR';
    if (openPorts.includes(34567)) return 'Posible DVR genérico';
    if (openPorts.includes(554)) return 'Dispositivo con RTSP (cámara/DVR)';
    if (openPorts.includes(9000)) return 'Posible DVR/NVR';
    return 'Dispositivo de red';
}

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
    console.log(`Servidor de escáner de red ejecutándose en puerto ${PORT}`);
    console.log(`Accede a http://localhost:${PORT}`);
});
