from enum import Enum
from typing import List

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field


app = FastAPI(
    title="Digital Services Monitor API",
    description=(
        "API educativa para consultar servicios digitales "
        "y gestionar incidentes tecnológicos."
    ),
    version="1.0.0",
)


class ServiceStatus(str, Enum):
    operational = "operational"
    degraded = "degraded"
    outage = "outage"


class IncidentSeverity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class IncidentStatus(str, Enum):
    open = "open"
    investigating = "investigating"
    resolved = "resolved"


class Service(BaseModel):
    id: int
    name: str
    status: ServiceStatus
    team: str
    uptime: float = Field(ge=0, le=100)


class IncidentCreate(BaseModel):
    service_id: int = Field(gt=0)
    title: str = Field(min_length=5, max_length=120)
    description: str = Field(min_length=10, max_length=500)
    severity: IncidentSeverity
    status: IncidentStatus = IncidentStatus.open


class IncidentUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=5,
        max_length=120,
    )
    description: str | None = Field(
        default=None,
        min_length=10,
        max_length=500,
    )
    severity: IncidentSeverity | None = None
    status: IncidentStatus | None = None


class Incident(BaseModel):
    id: int
    service_id: int
    title: str
    description: str
    severity: IncidentSeverity
    status: IncidentStatus


services: List[Service] = [
    Service(
        id=1,
        name="Payments API",
        status=ServiceStatus.operational,
        team="Platform",
        uptime=99.95,
    ),
    Service(
        id=2,
        name="Authentication Service",
        status=ServiceStatus.degraded,
        team="Security",
        uptime=98.70,
    ),
    Service(
        id=3,
        name="Notification API",
        status=ServiceStatus.operational,
        team="Messaging",
        uptime=99.80,
    ),
    Service(
        id=4,
        name="Maps API",
        status=ServiceStatus.outage,
        team="Infrastructure",
        uptime=96.40,
    ),
]


incidents: List[Incident] = [
    Incident(
        id=1,
        service_id=2,
        title="Aumento de errores de inicio de sesión",
        description=(
            "Se observa un incremento de respuestas 401 "
            "durante el proceso de autenticación."
        ),
        severity=IncidentSeverity.high,
        status=IncidentStatus.investigating,
    ),
    Incident(
        id=2,
        service_id=4,
        title="Servicio de mapas no disponible",
        description=(
            "Las solicitudes al proveedor de mapas están "
            "devolviendo errores de conexión."
        ),
        severity=IncidentSeverity.critical,
        status=IncidentStatus.open,
    ),
]


def get_service_or_404(service_id: int) -> Service:
    for service in services:
        if service.id == service_id:
            return service

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Servicio no encontrado.",
    )


def get_incident_or_404(incident_id: int) -> Incident:
    for incident in incidents:
        if incident.id == incident_id:
            return incident

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Incidente no encontrado.",
    )


@app.get(
    "/",
    tags=["Health"],
    summary="Verificar que la API está activa",
)
def root():
    return {
        "message": "Digital Services Monitor API activa",
        "docs": "/docs",
        "version": app.version,
    }


@app.get(
    "/services",
    response_model=dict,
    tags=["Services"],
    summary="Listar servicios digitales",
)
def list_services():
    return {
        "count": len(services),
        "items": services,
    }


@app.get(
    "/services/{service_id}",
    response_model=Service,
    tags=["Services"],
    summary="Consultar un servicio",
)
def get_service(service_id: int):
    return get_service_or_404(service_id)


@app.get(
    "/incidents",
    response_model=dict,
    tags=["Incidents"],
    summary="Listar incidentes",
)
def list_incidents(
    incident_status: IncidentStatus | None = None,
    severity: IncidentSeverity | None = None,
):
    filtered_incidents = incidents

    if incident_status is not None:
        filtered_incidents = [
            incident
            for incident in filtered_incidents
            if incident.status == incident_status
        ]

    if severity is not None:
        filtered_incidents = [
            incident
            for incident in filtered_incidents
            if incident.severity == severity
        ]

    return {
        "count": len(filtered_incidents),
        "items": filtered_incidents,
    }


@app.get(
    "/incidents/{incident_id}",
    response_model=Incident,
    tags=["Incidents"],
    summary="Consultar un incidente",
)
def get_incident(incident_id: int):
    return get_incident_or_404(incident_id)


@app.get(
    "/services/{service_id}/incidents",
    response_model=dict,
    tags=["Services"],
    summary="Consultar incidentes de un servicio",
)
def list_service_incidents(service_id: int):
    get_service_or_404(service_id)

    service_incidents = [
        incident
        for incident in incidents
        if incident.service_id == service_id
    ]

    return {
        "service_id": service_id,
        "count": len(service_incidents),
        "items": service_incidents,
    }


@app.post(
    "/incidents",
    response_model=Incident,
    status_code=status.HTTP_201_CREATED,
    tags=["Incidents"],
    summary="Registrar un incidente",
)
def create_incident(incident_data: IncidentCreate):
    get_service_or_404(incident_data.service_id)

    new_id = max(
        (incident.id for incident in incidents),
        default=0,
    ) + 1

    new_incident = Incident(
        id=new_id,
        **incident_data.model_dump(),
    )

    incidents.append(new_incident)

    return new_incident


@app.put(
    "/incidents/{incident_id}",
    response_model=Incident,
    tags=["Incidents"],
    summary="Actualizar un incidente",
)
def update_incident(
    incident_id: int,
    incident_data: IncidentUpdate,
):
    incident = get_incident_or_404(incident_id)

    update_data = incident_data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    for field, value in update_data.items():
        setattr(incident, field, value)

    return incident


@app.delete(
    "/incidents/{incident_id}",
    response_model=dict,
    tags=["Incidents"],
    summary="Eliminar un incidente",
)
def delete_incident(incident_id: int):
    incident = get_incident_or_404(incident_id)
    incidents.remove(incident)

    return {
        "message": "Incidente eliminado correctamente.",
        "item": incident,
    }


@app.get(
    "/summary",
    response_model=dict,
    tags=["Summary"],
    summary="Obtener resumen operativo",
)
def get_summary():
    operational_services = sum(
        service.status == ServiceStatus.operational
        for service in services
    )

    degraded_services = sum(
        service.status == ServiceStatus.degraded
        for service in services
    )

    outage_services = sum(
        service.status == ServiceStatus.outage
        for service in services
    )

    open_incidents = sum(
        incident.status != IncidentStatus.resolved
        for incident in incidents
    )

    high_priority_incidents = sum(
        incident.severity in {
            IncidentSeverity.high,
            IncidentSeverity.critical,
        }
        and incident.status != IncidentStatus.resolved
        for incident in incidents
    )

    return {
        "total_services": len(services),
        "operational_services": operational_services,
        "degraded_services": degraded_services,
        "outage_services": outage_services,
        "total_incidents": len(incidents),
        "open_incidents": open_incidents,
        "high_priority_incidents": high_priority_incidents,
    }

#pip install fastapi uvicorn
#uvicorn taller_fastapi:app --reload --host 0.0.0.0 --port 8000
#url generada + /docs
