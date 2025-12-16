# 🔧 GUÍA DE INSTALACIÓN - Solución de Problemas

## ❌ Error: "Could not read package.json"

Este error significa que los archivos no están en la carpeta correcta.

---

## ✅ SOLUCIÓN - Instalación Paso a Paso

### **Paso 1: Descargar TODOS los archivos**

Necesitas descargar estos archivos desde Claude:

**Archivos OBLIGATORIOS:**
- ✅ package.json
- ✅ network-scanner.js
- ✅ standalone-scanner.js
- ✅ cli-scanner.js
- ✅ scanner-client.html

**Archivos OPCIONALES pero recomendados:**
- ejemplo-integracion.html
- scan.ps1
- scan.sh
- INSTALAR.bat
- README.md
- INICIO-RAPIDO.md
- GUIA-COMANDOS.md
- GUIA-VSCODE.md

---

### **Paso 2: Copiar a tu carpeta**

1. Crea la carpeta si no existe:
   ```
   E:\User\Korex\dashboard\korex-scan-dvr\
   ```

2. Copia TODOS los archivos descargados a esa carpeta

3. Verifica que el archivo `package.json` esté en:
   ```
   E:\User\Korex\dashboard\korex-scan-dvr\package.json
   ```

---

### **Paso 3: Instalar dependencias**

Abre PowerShell o CMD en esa carpeta:

**Opción A - Doble click en INSTALAR.bat:**
```
Doble click en: INSTALAR.bat
(Esto instalará todo automáticamente)
```

**Opción B - Línea de comandos:**
```cmd
cd E:\User\Korex\dashboard\korex-scan-dvr
npm install
```

---

### **Paso 4: Verificar instalación**

Después de `npm install`, deberías tener:

```
E:\User\Korex\dashboard\korex-scan-dvr\
├── node_modules/          ← Debe existir después de npm install
├── package.json
├── network-scanner.js
├── standalone-scanner.js
├── cli-scanner.js
├── scanner-client.html
└── otros archivos...
```

---

### **Paso 5: Probar**

```cmd
node standalone-scanner.js find
```

---

## 🚨 Si TODAVÍA tienes errores:

### Error: "Node.js no reconocido"
**Solución:** Instala Node.js desde https://nodejs.org/

### Error: "npm no reconocido"
**Solución:** Node.js incluye npm, reinstala Node.js

### Error: "Cannot find module"
**Solución:** 
```cmd
npm install
```

### Error: Package.json todavía no se encuentra
**Solución:**
1. Abre PowerShell/CMD
2. Ejecuta: `cd E:\User\Korex\dashboard\korex-scan-dvr`
3. Ejecuta: `dir` (Windows) o `ls` (PowerShell)
4. Verifica que veas `package.json` en la lista
5. Si NO lo ves, los archivos no están ahí

---

## 📋 CHECKLIST de Archivos Mínimos

Verifica que estos archivos existan en tu carpeta:

```cmd
dir E:\User\Korex\dashboard\korex-scan-dvr
```

Debes ver AL MENOS:
- [ ] package.json
- [ ] network-scanner.js
- [ ] standalone-scanner.js
- [ ] cli-scanner.js

---

## 🔍 Verificación Manual

### Windows PowerShell:
```powershell
# Ir a la carpeta
cd E:\User\Korex\dashboard\korex-scan-dvr

# Ver archivos
ls

# Verificar package.json existe
Test-Path .\package.json

# Instalar
npm install

# Probar
node standalone-scanner.js interfaces
```

### CMD (Símbolo del sistema):
```cmd
REM Ir a la carpeta
cd E:\User\Korex\dashboard\korex-scan-dvr

REM Ver archivos
dir

REM Instalar
npm install

REM Probar
node standalone-scanner.js interfaces
```

---

## 💡 MÉTODO ALTERNATIVO - Sin package.json

Si no puedes hacer funcionar npm, usa solo el archivo standalone:

1. Solo necesitas descargar:
   - **standalone-scanner.js**

2. Ejecuta directamente:
   ```cmd
   node standalone-scanner.js find
   ```

Pero necesitarás las dependencias del sistema (Node.js instalado).

---

## 🆘 Última Opción - Crear package.json manualmente

Si el archivo no se descargó, créalo manualmente:

1. Crea un archivo llamado `package.json` 

2. Copia este contenido:

```json
{
  "name": "network-dvr-scanner",
  "version": "1.0.0",
  "description": "Escáner de red local para encontrar dispositivos DVR",
  "main": "network-scanner.js",
  "scripts": {
    "start": "node network-scanner.js",
    "dev": "nodemon network-scanner.js",
    "cli": "node cli-scanner.js",
    "standalone": "node standalone-scanner.js",
    "interfaces": "node standalone-scanner.js interfaces",
    "find": "node standalone-scanner.js find",
    "scan": "node cli-scanner.js scan",
    "help": "node cli-scanner.js help"
  },
  "keywords": [
    "network",
    "scanner",
    "dvr",
    "port-scanner"
  ],
  "author": "",
  "license": "MIT",
  "dependencies": {
    "express": "^4.18.2",
    "cors": "^2.8.5"
  },
  "devDependencies": {
    "nodemon": "^3.0.1"
  }
}
```

3. Guarda el archivo

4. Ejecuta: `npm install`

---

## 📞 Soporte

Si después de seguir todos estos pasos TODAVÍA tienes problemas:

1. Verifica que Node.js esté instalado: `node --version`
2. Verifica que estés en la carpeta correcta: `pwd` o `cd`
3. Lista los archivos: `dir` o `ls`
4. Comparte el error exacto que recibes

---

## ✅ Éxito se ve así:

```
E:\User\Korex\dashboard\korex-scan-dvr>npm install

added 57 packages in 3s

E:\User\Korex\dashboard\korex-scan-dvr>node standalone-scanner.js find

═══════════════════════════════════════
    ESCÁNER DVR STANDALONE
═══════════════════════════════════════

📹 Buscando dispositivos DVR...
```

---

**¡No te rindas! El problema es solo de copiar los archivos correctamente.** 🚀
