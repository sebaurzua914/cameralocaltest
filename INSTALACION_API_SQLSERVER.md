# Guía de Instalación - API ASP.NET MVC con SQL Server

Esta guía te ayudará a configurar tu propio servidor para almacenar los datos de las cámaras en SQL Server usando una API ASP.NET MVC en IIS.

---

## 📋 Requisitos Previos

### En tu VPS Windows Server:
- ✅ Windows Server 2016 o superior
- ✅ IIS (Internet Information Services) instalado
- ✅ SQL Server 2016 o superior
- ✅ .NET Framework 4.7.2 o superior
- ✅ Visual Studio 2019/2022 (para compilar el proyecto)

### En tu máquina con Python (cámara):
- ✅ Python 3.8 o superior
- ✅ Librería `requests` instalada

---

## 🗄️ PASO 1: Configurar Base de Datos SQL Server

### 1.1 Crear la Base de Datos

Abre **SQL Server Management Studio** y ejecuta:

```sql
CREATE DATABASE KorexCameraDB;
GO
USE KorexCameraDB;
GO
```

### 1.2 Crear las Tablas

Ejecuta el script SQL que se encuentra en `sql/create_tables.sql`:

```bash
# Ruta del archivo:
# camera-renni-v2/sql/create_tables.sql
```

O copia y pega el contenido directamente en SQL Server Management Studio.

### 1.3 Crear Usuario para la API (Recomendado)

```sql
-- Crear login
CREATE LOGIN KorexApiUser WITH PASSWORD = 'TuPasswordSeguro123!';
GO

-- Usar la base de datos
USE KorexCameraDB;
GO

-- Crear usuario
CREATE USER KorexApiUser FOR LOGIN KorexApiUser;
GO

-- Dar permisos
ALTER ROLE db_datareader ADD MEMBER KorexApiUser;
ALTER ROLE db_datawriter ADD MEMBER KorexApiUser;
GO
```

---

## 🏗️ PASO 2: Crear el Proyecto ASP.NET MVC en Visual Studio

### 2.1 Crear Nuevo Proyecto

1. Abre Visual Studio
2. **Archivo → Nuevo → Proyecto**
3. Selecciona **"Aplicación web ASP.NET (.NET Framework)"**
4. Nombre: `KorexCameraApi`
5. Framework: **.NET Framework 4.7.2** o superior
6. Plantilla: **Web API**

### 2.2 Instalar Paquetes NuGet

Abre la **Consola del Administrador de paquetes** y ejecuta:

```powershell
Install-Package EntityFramework -Version 6.4.4
Install-Package Microsoft.AspNet.WebApi.Cors -Version 5.2.9
Install-Package Newtonsoft.Json -Version 13.0.3
```

### 2.3 Agregar los Archivos del Proyecto

Copia los siguientes archivos a tu proyecto:

```
KorexCameraApi/
├── Models/
│   └── TransactionModels.cs       (de: dotnet/Models/TransactionModels.cs)
├── Data/
│   └── KorexDbContext.cs          (de: dotnet/Data/KorexDbContext.cs)
├── Controllers/
│   └── CameraDataController.cs    (de: dotnet/Controllers/CameraDataController.cs)
└── Web.config                      (modificar con tu conexión)
```

### 2.4 Configurar Web.config

Abre `Web.config` y modifica la cadena de conexión:

```xml
<connectionStrings>
  <add name="KorexConnection"
       connectionString="Data Source=TU_SERVIDOR;Initial Catalog=KorexCameraDB;User ID=KorexApiUser;Password=TuPasswordSeguro123!;MultipleActiveResultSets=True"
       providerName="System.Data.SqlClient" />
</connectionStrings>
```

**Ejemplos:**
- Servidor local: `Data Source=localhost;...`
- Servidor remoto: `Data Source=192.168.1.100;...`
- Instancia nombrada: `Data Source=SERVIDOR\SQLEXPRESS;...`

### 2.5 Habilitar CORS (Importante)

En `App_Start/WebApiConfig.cs`, agrega:

```csharp
using System.Web.Http;
using System.Web.Http.Cors;

public static class WebApiConfig
{
    public static void Register(HttpConfiguration config)
    {
        // Habilitar CORS
        var cors = new EnableCorsAttribute("*", "*", "*");
        config.EnableCors(cors);

        // Rutas de la API
        config.MapHttpAttributeRoutes();

        config.Routes.MapHttpRoute(
            name: "DefaultApi",
            routeTemplate: "api/{controller}/{id}",
            defaults: new { id = RouteParameter.Optional }
        );
    }
}
```

### 2.6 Compilar el Proyecto

1. **Compilar → Compilar solución** (Ctrl+Shift+B)
2. Verifica que no haya errores

---

## 🌐 PASO 3: Publicar en IIS

### 3.1 Publicar desde Visual Studio

1. Click derecho en el proyecto → **Publicar**
2. Destino: **Carpeta**
3. Ubicación: `C:\inetpub\wwwroot\KorexCameraApi`
4. Click en **Publicar**

### 3.2 Configurar IIS

1. Abre **Administrador de IIS**
2. **Sitios → Sitio web predeterminado → Agregar aplicación**
   - Alias: `KorexCameraApi`
   - Ruta física: `C:\inetpub\wwwroot\KorexCameraApi`
   - Grupo de aplicaciones: **DefaultAppPool** (.NET v4.0)
3. Click **Aceptar**

### 3.3 Verificar Permisos

Asegúrate de que el usuario `IIS_IUSRS` tenga permisos en la carpeta:

```powershell
# PowerShell (ejecutar como Administrador)
icacls "C:\inetpub\wwwroot\KorexCameraApi" /grant "IIS_IUSRS:(OI)(CI)F" /T
```

### 3.4 Probar la API

Abre un navegador y visita:

```
http://localhost/KorexCameraApi/api/camera/health
```

Deberías ver una respuesta JSON:

```json
{
  "Success": true,
  "Message": "API funcionando correctamente",
  "Data": {
    "DatabaseConnected": true,
    "Timestamp": "2025-11-03T...",
    "Version": "1.0.0"
  }
}
```

---

## 🐍 PASO 4: Configurar Python para Usar la API

### 4.1 Instalar Dependencias

```bash
cd camera-renni-v2
pip install requests
```

O actualiza todas las dependencias:

```bash
pip install -r requirements.txt
```

### 4.2 Actualizar config.py

Edita `src/config.py` y cambia `REDIS_URL` a la URL de tu API:

```python
# Si tu VPS tiene IP 192.168.1.100:
REDIS_URL = "http://192.168.1.100/KorexCameraApi/api/camera"

# Si estás probando localmente:
REDIS_URL = "http://localhost/KorexCameraApi/api/camera"

# Si usas un dominio:
REDIS_URL = "http://tu-dominio.com/KorexCameraApi/api/camera"
```

### 4.3 Probar la Conexión

Ejecuta tu aplicación Python:

```bash
python main.py
```

Al iniciar deberías ver:

```
Connected to API successfully!
API Response: {'Success': True, 'Message': 'API funcionando correctamente', ...}
```

---

## 🔒 PASO 5: Seguridad (Opcional pero Recomendado)

### 5.1 Configurar HTTPS en IIS

1. Obtén un certificado SSL
2. En IIS, agrega enlace HTTPS en el sitio
3. Actualiza `REDIS_URL` en Python a `https://...`

### 5.2 Agregar Autenticación a la API

Puedes agregar autenticación básica o API Key en el `CameraDataController.cs`:

```csharp
// Ejemplo de API Key simple
private bool ValidateApiKey(HttpRequestMessage request)
{
    if (request.Headers.Contains("X-API-Key"))
    {
        var apiKey = request.Headers.GetValues("X-API-Key").FirstOrDefault();
        return apiKey == "TU_API_KEY_SECRETA";
    }
    return false;
}
```

### 5.3 Configurar Firewall

Si tu API está en un VPS público, configura el firewall para permitir solo IPs específicas.

---

## 🧪 PASO 6: Verificar que Todo Funcione

### 6.1 Ejecutar la Aplicación Python

```bash
python main.py
```

### 6.2 Verificar Datos en SQL Server

Después de que la aplicación capture algunas transacciones:

```sql
USE KorexCameraDB;
GO

-- Ver transacciones
SELECT TOP 10 * FROM Transactions ORDER BY CreatedAt DESC;

-- Ver logs
SELECT TOP 10 * FROM TransactionLogs ORDER BY CreatedAt DESC;

-- Ver anomalías
SELECT TOP 10 * FROM AnomalyAlerts ORDER BY CreatedAt DESC;

-- Resumen del día
SELECT * FROM vw_DailyTransactionSummary
WHERE LogDate = CAST(GETDATE() AS DATE);
```

---

## 📊 Endpoints Disponibles

### POST: Guardar Transacción
```
POST http://tu-servidor/KorexCameraApi/api/camera/transaction
Content-Type: application/json

{
  "TransactionType": "transaccion:123:456",
  "Actions": ["caja_abierta", "pago_tarjeta"]
}
```

### POST: Guardar Log
```
POST http://tu-servidor/KorexCameraApi/api/camera/log
Content-Type: application/json

{
  "ClientId": "123",
  "CashierId": "456",
  "Razon": "Salida de cliente",
  "Eventos": "caja_abierta, pago_tarjeta",
  "Duracion": 45.5,
  "Inicio": "2025-11-03 10:30:00",
  "Fin": "2025-11-03 10:30:45",
  "PaymentMethod": "pago_tarjeta",
  "Type": "Normal"
}
```

### POST: Guardar Anomalía
```
POST http://tu-servidor/KorexCameraApi/api/camera/anomaly
Content-Type: application/json

{
  "Tipo": "Anomalía Caja Abierta",
  "Descripcion": "Caja registradora abierta por más de 20 segundos",
  "Timestamp": "2025-11-03 10:35:00",
  "Estado_Transaccion": "TransactionActiveState",
  "Cliente_ID": "123",
  "Cajero_ID": "456",
  "Severidad": "ALTA"
}
```

### GET: Health Check
```
GET http://tu-servidor/KorexCameraApi/api/camera/health
```

### GET: Resumen del Día
```
GET http://tu-servidor/KorexCameraApi/api/camera/summary/today
```

---

## 🐛 Solución de Problemas

### Error: "Could not load file or assembly EntityFramework"
```bash
# En Visual Studio
Update-Package EntityFramework -Reinstall
```

### Error: "Cannot open database"
- Verifica que SQL Server esté corriendo
- Verifica la cadena de conexión en `Web.config`
- Verifica permisos del usuario SQL

### Error: "HTTP 404 Not Found"
- Verifica que la aplicación esté publicada en IIS
- Verifica la ruta: `http://servidor/KorexCameraApi/api/camera/health`

### Error: "Connection refused" desde Python
- Verifica que el firewall permita conexiones al puerto 80/443
- Verifica que la URL en `config.py` sea correcta
- Usa `ping` o `telnet` para verificar conectividad

### Error: "CORS policy blocked"
- Verifica que CORS esté habilitado en `WebApiConfig.cs`
- Verifica headers en `Web.config`

---

## 📝 Notas Finales

✅ **Ventajas de esta solución:**
- Control total sobre tus datos
- No dependes de servicios externos (Redis Cloud)
- Puedes crear reportes personalizados en SQL
- Fácil integración con otras aplicaciones
- Menor latencia si todo está en tu red local

⚠️ **Consideraciones:**
- Mantén SQL Server actualizado
- Haz backups regulares de la base de datos
- Monitorea el espacio en disco
- Considera agregar índices si el volumen de datos crece

---

## 📞 Soporte

Si tienes problemas, revisa:
1. Logs de IIS: `C:\inetpub\logs\LogFiles`
2. Logs de Windows Event Viewer
3. Consola de Python para errores de conexión

---

**¡Listo!** Ahora tienes tu propio servidor para almacenar datos de cámaras. 🎉
