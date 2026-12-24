from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from app.models import (
    Flow,
    FlowCreate,
    FlowUpdate,
    Project,
    ProjectCreate,
    ProjectSummary,
    ProjectUpdate,
    PrototypeUpdate,
    RequirementDoc,
    RequirementDocCreate,
    RequirementDocUpdate,
    utc_now_iso,
)
from app.services.html_exporter import build_standalone_html
from app.services.store import store

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[ProjectSummary])
def list_projects() -> list[ProjectSummary]:
    return store.list_projects()


@router.post("", response_model=Project, status_code=201)
def create_project(payload: ProjectCreate) -> Project:
    proj = Project(
        name=payload.name.strip(),
        description=payload.description.strip(),
        prototypeName=payload.prototypeName or "prototype.html",
        prototypeHtml=payload.prototypeHtml,
    )
    return store.save_project(proj)


@router.get("/{project_id}", response_model=Project)
def get_project(project_id: str) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    return proj


@router.patch("/{project_id}", response_model=Project)
def update_project(project_id: str, payload: ProjectUpdate) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    if payload.name is not None:
        proj.name = payload.name.strip()
    if payload.description is not None:
        proj.description = payload.description.strip()
    return store.save_project(proj)


@router.delete("/{project_id}")
def delete_project(project_id: str) -> dict[str, bool]:
    deleted = store.delete_project(project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="项目不存在")
    return {"deleted": True}


# --- Prototype HTML ---


@router.put("/{project_id}/prototype", response_model=Project)
def update_prototype(project_id: str, payload: PrototypeUpdate) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    proj.prototypeName = payload.prototypeName or "prototype.html"
    proj.prototypeHtml = payload.prototypeHtml
    return store.save_project(proj)


@router.post("/{project_id}/prototype/upload", response_model=Project)
async def upload_prototype_file(
    project_id: str,
    file: UploadFile = File(...),
) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    raw = await file.read()
    try:
        html = raw.decode("utf-8")
    except UnicodeDecodeError:
        html = raw.decode("gb18030", errors="replace")
    proj.prototypeName = file.filename or "prototype.html"
    proj.prototypeHtml = html
    return store.save_project(proj)


# --- Requirement Docs ---


@router.post("/{project_id}/requirements", response_model=Project)
def add_requirement(project_id: str, payload: RequirementDocCreate) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    doc = RequirementDoc(
        title=payload.title.strip(),
        content=payload.content,
        sourceType=payload.sourceType,
    )
    proj.requirements.append(doc)
    return store.save_project(proj)


@router.post("/{project_id}/requirements/upload", response_model=Project)
async def upload_requirement_file(
    project_id: str,
    file: UploadFile = File(...),
) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    raw = await file.read()
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError:
        content = raw.decode("gb18030", errors="replace")
    filename = file.filename or "需求文档.md"
    source_type = "markdown" if filename.lower().endswith(".md") else "text"
    proj.requirements.append(
        RequirementDoc(title=filename, content=content, sourceType=source_type)
    )
    return store.save_project(proj)


@router.patch("/{project_id}/requirements/{doc_id}", response_model=Project)
def update_requirement(
    project_id: str,
    doc_id: str,
    payload: RequirementDocUpdate,
) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    for doc in proj.requirements:
        if doc.id == doc_id:
            if payload.title is not None:
                doc.title = payload.title.strip()
            if payload.content is not None:
                doc.content = payload.content
            doc.updatedAt = utc_now_iso()
            return store.save_project(proj)
    raise HTTPException(status_code=404, detail="需求文档不存在")


@router.delete("/{project_id}/requirements/{doc_id}", response_model=Project)
def delete_requirement(project_id: str, doc_id: str) -> Project:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    before = len(proj.requirements)
    proj.requirements = [d for d in proj.requirements if d.id != doc_id]
    if len(proj.requirements) == before:
        raise HTTPException(status_code=404, detail="需求文档不存在")
    return store.save_project(proj)


# --- Flows ---


@router.post("/{project_id}/flows", response_model=Flow, status_code=201)
def create_flow(project_id: str, payload: FlowCreate) -> Flow:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    flow = Flow(
        name=payload.name.strip(),
        description=payload.description.strip(),
        source=payload.source,
        steps=payload.steps,
    )
    proj.flows.append(flow)
    store.save_project(proj)
    return flow


@router.put("/{project_id}/flows/{flow_id}", response_model=Flow)
def update_flow(project_id: str, flow_id: str, payload: FlowUpdate) -> Flow:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    for flow in proj.flows:
        if flow.id == flow_id:
            if payload.name is not None:
                flow.name = payload.name.strip()
            if payload.description is not None:
                flow.description = payload.description.strip()
            if payload.source is not None:
                flow.source = payload.source
            if payload.steps is not None:
                flow.steps = payload.steps
            flow.updatedAt = utc_now_iso()
            store.save_project(proj)
            return flow
    raise HTTPException(status_code=404, detail="流程不存在")


@router.delete("/{project_id}/flows/{flow_id}")
def delete_flow(project_id: str, flow_id: str) -> dict[str, bool]:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    before = len(proj.flows)
    proj.flows = [f for f in proj.flows if f.id != flow_id]
    if len(proj.flows) == before:
        raise HTTPException(status_code=404, detail="流程不存在")
    store.save_project(proj)
    return {"deleted": True}


# --- Standalone HTML Export ---


@router.get("/{project_id}/export/html")
def export_standalone_html(project_id: str) -> Response:
    proj = store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    html = build_standalone_html(proj)
    filename = f"{proj.name or 'reqflow'}-demo.html"
    encoded = quote(filename)
    return Response(
        content=html,
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded}",
        },
    )
