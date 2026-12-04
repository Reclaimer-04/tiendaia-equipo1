import os
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import (
    Column,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    delete,
    insert,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError
from cripto import DatoAlterado, cifrar, descifrar, indice
from seguridad import requiere_servicio


engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
meta = MetaData()
clientes = Table(
    "clientes",
    meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("nombre", String(100), nullable=False),
    Column("correo_cif", String(255), nullable=False),
    Column("correo_idx", String(64), nullable=False, unique=True),
)
meta.create_all(engine)

app = FastAPI(title="TiendaIA Clientes", dependencies=[Depends(requiere_servicio)])


class ClienteIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    correo: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=120)


def a_fila(cli: ClienteIn) -> dict:
    return {
        "nombre": cli.nombre,
        "correo_cif": cifrar(cli.correo),
        "correo_idx": indice(cli.correo),
    }


def a_json(fila) -> dict:
    try:
        correo = descifrar(fila.correo_cif)
    except DatoAlterado:
        raise HTTPException(500, f"Integridad comprometida en el cliente {fila.id}")
    return {"id": fila.id, "nombre": fila.nombre, "correo": correo}


@app.get("/health")
def salud():
    return {"servicio": "clientes", "status": "ok"}


@app.get("/clientes")
def listar():
    with engine.connect() as c:
        return [a_json(f) for f in c.execute(select(clientes))]


@app.get("/clientes/buscar")
def buscar(correo: str):
    with engine.connect() as c:
        f = c.execute(
            select(clientes).where(clientes.c.correo_idx == indice(correo))
        ).first()
    if f is None:
        raise HTTPException(404, "Cliente no encontrado")
    return a_json(f)


@app.get("/clientes/{cliente_id}")
def obtener(cliente_id: int):
    with engine.connect() as c:
        f = c.execute(select(clientes).where(clientes.c.id == cliente_id)).first()
    if f is None:
        raise HTTPException(404, "Cliente no encontrado")
    return a_json(f)


@app.post("/clientes", status_code=201)
def crear(cli: ClienteIn):
    try:
        with engine.begin() as c:
            r = c.execute(insert(clientes).values(**a_fila(cli)))
    except IntegrityError:
        raise HTTPException(409, "El correo ya está registrado")
    return {"id": r.inserted_primary_key[0], **cli.model_dump()}


@app.put("/clientes/{cliente_id}")
def actualizar(cliente_id: int, cli: ClienteIn):
    with engine.begin() as c:
        r = c.execute(
            update(clientes).where(clientes.c.id == cliente_id).values(**a_fila(cli))
        )
    if r.rowcount == 0:
        raise HTTPException(404, "Cliente no encontrado")
    return {"id": cliente_id, **cli.model_dump()}


@app.delete("/clientes/{cliente_id}", status_code=204)
def eliminar(cliente_id: int):
    with engine.begin() as c:
        r = c.execute(delete(clientes).where(clientes.c.id == cliente_id))
    if r.rowcount == 0:
        raise HTTPException(404, "Cliente no encontrado")