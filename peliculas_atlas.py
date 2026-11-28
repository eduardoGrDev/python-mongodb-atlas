"""Aplicación de consola para practicar CRUD en sample_mflix.movies."""

from getpass import GetPassWarning, getpass
from os import getenv
from warnings import catch_warnings, simplefilter

from bson import ObjectId
from pymongo import MongoClient
from pymongo.errors import ConfigurationError, OperationFailure
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError


MARCA_PRACTICA = "uach-crud-atlas-6.9"


def leer_titulo():
    titulo = input("Título de la película: ").strip()
    if not titulo:
        raise ValueError("Escribe un título.")
    return titulo


def leer_anio(mensaje="Año de estreno: "):
    anio = input(mensaje).strip()
    if not (anio.isascii() and anio.isdecimal() and len(anio) == 4):
        raise ValueError("Escribe un año de cuatro dígitos.")
    return int(anio)


def mostrar_pelicula(pelicula):
    generos = ", ".join(pelicula.get("genres") or [])
    print(f"ID: {pelicula['_id']}")
    print(f"Título: {pelicula['title']}")
    print(f"Año: {pelicula.get('year', 'Sin año')}")
    print(f"Géneros: {generos or 'Sin géneros'}")


def filtro_practica():
    identificador = input("ID de la película de práctica: ").strip()
    if not ObjectId.is_valid(identificador):
        raise ValueError("El ID debe tener 24 dígitos hexadecimales.")
    return {
        "_id": ObjectId(identificador),
        "practica_uach": MARCA_PRACTICA,
    }


def crear(peliculas):
    titulo = leer_titulo()
    anio = leer_anio()
    entrada = input("Géneros separados por comas: ")
    generos = [parte.strip() for parte in entrada.split(",")]
    pelicula = {
        "title": titulo,
        "year": anio,
        "genres": [genero for genero in generos if genero],
        "practica_uach": MARCA_PRACTICA,
    }
    resultado = peliculas.insert_one(pelicula)
    print("\nPelícula creada.")
    mostrar_pelicula({**pelicula, "_id": resultado.inserted_id})


def consultar(peliculas):
    criterio = input("Título exacto o ID de la película: ").strip()
    if not criterio:
        raise ValueError("Escribe un título o un ID.")
    filtro = {"title": criterio}
    if ObjectId.is_valid(criterio):
        filtro = {"$or": [filtro, {"_id": ObjectId(criterio)}]}
    pelicula = peliculas.find_one(filtro)
    if pelicula is None:
        print("\nNo se encontró la película.")
        return
    print("\nPelícula encontrada.")
    mostrar_pelicula(pelicula)


def actualizar(peliculas):
    filtro = filtro_practica()
    anio = leer_anio("Nuevo año de estreno: ")
    resultado = peliculas.update_one(filtro, {"$set": {"year": anio}})
    print(f"\nCoincidencias: {resultado.matched_count}")
    print(f"Documentos modificados: {resultado.modified_count}")
    pelicula = peliculas.find_one(filtro)
    if pelicula is not None:
        mostrar_pelicula(pelicula)


def eliminar(peliculas):
    filtro = filtro_practica()
    pelicula = peliculas.find_one(filtro)
    if pelicula is None:
        print("\nNo se encontró una película de práctica con ese ID.")
        return
    mostrar_pelicula(pelicula)
    confirmacion = input("Escribe ELIMINAR para confirmar: ").strip()
    if confirmacion != "ELIMINAR":
        print("Eliminación cancelada.")
        return
    resultado = peliculas.delete_one(filtro)
    print(f"\nDocumentos eliminados: {resultado.deleted_count}")
    if peliculas.find_one({"_id": filtro["_id"]}) is None:
        print("Verificación por ID: la película ya no está en la colección.")


def ejecutar_menu(peliculas):
    opciones = {
        "1": ("Crear película", crear),
        "2": ("Consultar película", consultar),
        "3": ("Actualizar año de estreno", actualizar),
        "4": ("Eliminar película", eliminar),
    }
    while True:
        print("\nMenú CRUD")
        for clave, (etiqueta, _) in opciones.items():
            print(f"{clave}. {etiqueta}")
        print("0. Salir")
        seleccion = input("Opción: ").strip()
        if seleccion == "0":
            return
        if seleccion not in opciones:
            print("Elige una opción del menú.")
            continue
        try:
            opciones[seleccion][1](peliculas)
        except ValueError as error:
            print(error)
        except OperationFailure as error:
            print(f"Operación rechazada por MongoDB (código {error.code}).")


def main():
    try:
        uri = getenv("MONGODB_URI", "").strip()
        if not uri:
            with catch_warnings():
                simplefilter("error", GetPassWarning)
                uri = getpass("URI de Atlas (entrada oculta): ").strip()
        if not uri:
            print("Falta la URI de MongoDB Atlas.")
            return 1

        with MongoClient(uri, serverSelectionTimeoutMS=8000) as cliente:
            cliente.admin.command("ping")
            peliculas = cliente["sample_mflix"]["movies"]
            if peliculas.find_one({}, {"_id": 1}) is None:
                print("Carga los datos de ejemplo sample_mflix en Atlas.")
                return 1
            print(f"Conexión correcta: {peliculas.full_name}")
            ejecutar_menu(peliculas)
    except GetPassWarning:
        print("Usa una terminal que pueda ocultar la entrada.")
        return 1
    except ConfigurationError:
        print("Revisa el formato de la URI y que PyMongo esté instalado.")
        return 1
    except ServerSelectionTimeoutError:
        print("Revisa la IP autorizada y el estado del clúster.")
        return 1
    except OperationFailure as error:
        print(f"Revisa usuario, contraseña y permisos (cód. {error.code}).")
        return 1
    except PyMongoError:
        print("Se interrumpió la comunicación con MongoDB.")
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nSesión terminada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

