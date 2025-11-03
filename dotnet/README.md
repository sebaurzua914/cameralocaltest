# Proyecto API ASP.NET MVC - Korex Camera

Este directorio contiene los archivos para crear la API ASP.NET MVC que reemplaza Redis y guarda los datos en SQL Server.

**✅ Usa ADO.NET directo - Sin Entity Framework**
**✅ Compatible con .NET Framework 4.7.2**
**✅ Ligero y eficiente**

## 📁 Estructura de Archivos

```
dotnet/
├── Controllers/
│   └── CameraDataController.cs    # Controlador principal de la API
├── Models/
│   └── TransactionModels.cs       # Modelos y DTOs
├── Data/
│   └── KorexDbContext.cs          # Data Access Layer con ADO.NET
├── Web.config.example             # Configuración de ejemplo
├── packages.config.example        # Paquetes NuGet necesarios
└── README.md                      # Este archivo
```

## 🚀 Inicio Rápido

### 1. Crear Proyecto en Visual Studio

1. **Archivo → Nuevo → Proyecto**
2. Selecciona **"Aplicación web ASP.NET (.NET Framework)"**
3. Nombre: `KorexCameraApi`
4. Framework: **.NET Framework 4.7.2**
5. Plantilla: **Web API**

### 2. Instalar Dependencias NuGet

**IMPORTANTE:** Este proyecto NO usa Entity Framework, solo Web API y CORS.

```powershell
Install-Package Microsoft.AspNet.WebApi -Version 5.2.9
Install-Package Microsoft.AspNet.WebApi.Cors -Version 5.2.9
Install-Package Newtonsoft.Json -Version 13.0.3
```

O copia el archivo `packages.config.example` a tu proyecto y Visual Studio restaurará automáticamente.

### 3. Copiar Archivos

Copia los archivos de este directorio a tu proyecto:
- `Controllers/CameraDataController.cs` → `Controllers/`
- `Models/TransactionModels.cs` → `Models/`
- `Data/KorexDbContext.cs` → `Data/`

### 4. Configurar Web.config

Modifica `Web.config` con tu cadena de conexión:

```xml
<connectionStrings>
  <add name="KorexConnection"
       connectionString="Data Source=TU_SERVIDOR;Initial Catalog=KorexCameraDB;User ID=TU_USUARIO;Password=TU_PASSWORD;MultipleActiveResultSets=True"
       providerName="System.Data.SqlClient" />
</connectionStrings>
```

### 5. Habilitar CORS

En `App_Start/WebApiConfig.cs`:

```csharp
using System.Web.Http.Cors;

public static void Register(HttpConfiguration config)
{
    var cors = new EnableCorsAttribute("*", "*", "*");
    config.EnableCors(cors);

    config.MapHttpAttributeRoutes();
}
```

### 6. Publicar en IIS

1. Click derecho en proyecto → **Publicar**
2. Carpeta: `C:\inetpub\wwwroot\KorexCameraApi`
3. Crear aplicación en IIS con alias `KorexCameraApi`

## 🧪 Probar la API

```bash
# Desde el directorio raíz del proyecto Python
python test_api_connection.py
```

O visita en tu navegador:
```
http://localhost/KorexCameraApi/api/camera/health
```

## 📚 Documentación Completa

Ver [INSTALACION_API_SQLSERVER.md](../INSTALACION_API_SQLSERVER.md) para instrucciones detalladas.

## 🔗 Endpoints Disponibles

- `POST /api/camera/transaction` - Guardar transacción
- `POST /api/camera/log` - Guardar log
- `POST /api/camera/anomaly` - Guardar anomalía
- `GET /api/camera/health` - Health check
- `GET /api/camera/summary/today` - Resumen del día

## ⚙️ Requisitos

- Windows Server 2016+
- IIS instalado
- SQL Server 2016+
- .NET Framework 4.7.2+
- Visual Studio 2019/2022

## 🎯 Ventajas de usar ADO.NET (sin Entity Framework)

✅ **Ligero:** Sin dependencias pesadas de Entity Framework
✅ **Rápido:** Acceso directo a la base de datos
✅ **Simple:** Más fácil de debuggear y mantener
✅ **Compatible:** Funciona en cualquier servidor con .NET Framework 4.7.2
✅ **Control total:** Consultas SQL optimizadas

## 🐛 Problemas Comunes

### Error 404 Not Found
- Verifica que la aplicación esté correctamente publicada en IIS
- Verifica la ruta: `http://servidor/KorexCameraApi/api/camera/health`

### Error de conexión a base de datos
- Verifica la cadena de conexión en Web.config
- Verifica que SQL Server esté corriendo
- Verifica permisos del usuario SQL
- Prueba la conexión desde SQL Server Management Studio

### Error CORS
- Asegúrate de haber habilitado CORS en WebApiConfig.cs
- Verifica que el paquete NuGet Microsoft.AspNet.WebApi.Cors esté instalado

### Error: "Could not load file or assembly"
- NO instales Entity Framework - este proyecto no lo necesita
- Solo instala los paquetes listados en packages.config.example
- Si ya instalaste EF por error, desinstálalo

---

**¿Necesitas ayuda?** Revisa la documentación completa o los logs de IIS.
