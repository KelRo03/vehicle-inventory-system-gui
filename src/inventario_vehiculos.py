#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
inventario_vehiculos.py

Aplicación GUI para gestionar un inventario de vehículos.
Roles: ADMIN (registro/edición/eliminación) y CLIENTE (buscar, filtrar, comprar).
Persistencia: archivo JSON en carpeta ../data/vehiculos.json
"""

from __future__ import annotations
import json
import logging
from pathlib import Path
import re
import tkinter as tk
from tkinter import messagebox, simpledialog, scrolledtext, ttk
from typing import List, Dict, Any, Optional

# --------------------------
# Configuración y constantes
# --------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DATA_FILE = DATA_DIR / "vehiculos.json"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"

ADMIN_USER = "admin"
ADMIN_PASS = "1234"

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# --------------------------
# Modelos y persistencia
# --------------------------
class Vehiculo:
    """Modelo de datos para un vehículo."""
    def __init__(self, placa: str, marca: str, modelo: str, anio: int, precio: float, vendido: bool = False) -> None:
        self.placa = placa
        self.marca = marca
        self.modelo = modelo
        self.anio = int(anio)
        self.precio = float(precio)
        self.vendido = bool(vendido)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "placa": self.placa,
            "marca": self.marca,
            "modelo": self.modelo,
            "anio": self.anio,
            "precio": self.precio,
            "vendido": self.vendido,
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Vehiculo":
        return Vehiculo(
            placa=d["placa"],
            marca=d["marca"],
            modelo=d["modelo"],
            anio=d["anio"],
            precio=d["precio"],
            vendido=d.get("vendido", False),
        )

class Inventario:
    """Repositorio en memoria con persistencia en JSON."""
    def __init__(self, archivo: Path = DATA_FILE) -> None:
        self.archivo = archivo
        self.vehiculos: List[Vehiculo] = []
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        self.cargar_datos()

    def registrar(self, vehiculo: Vehiculo) -> None:
        if any(v.placa == vehiculo.placa for v in self.vehiculos):
            logger.warning("Intento de registrar placa duplicada: %s", vehiculo.placa)
            raise ValueError("Ya existe un vehículo con esa placa.")
        self.vehiculos.append(vehiculo)
        self.guardar_datos()
        logger.info("Vehículo registrado: %s", vehiculo.placa)

    def consultar(self, criterio: str, valor: str) -> List[Vehiculo]:
        valor_lower = valor.lower()
        resultado = [v for v in self.vehiculos if valor_lower in str(getattr(v, criterio, "")).lower()]
        logger.debug("Consulta criterio=%s valor=%s -> %d resultados", criterio, valor, len(resultado))
        return resultado

    def modificar(self, placa: str, nuevo_dato: Dict[str, Any]) -> None:
        for v in self.vehiculos:
            if v.placa == placa:
                v.marca = nuevo_dato.get("marca", v.marca) or v.marca
                v.modelo = nuevo_dato.get("modelo", v.modelo) or v.modelo
                v.anio = int(nuevo_dato.get("anio", v.anio) or v.anio)
                v.precio = float(nuevo_dato.get("precio", v.precio) or v.precio)
                self.guardar_datos()
                logger.info("Vehículo modificado: %s", placa)
                return
        logger.error("Vehículo no encontrado para modificar: %s", placa)
        raise ValueError("Vehículo no encontrado.")

    def eliminar(self, placa: str) -> None:
        original = len(self.vehiculos)
        self.vehiculos = [v for v in self.vehiculos if v.placa != placa]
        if len(self.vehiculos) < original:
            self.guardar_datos()
            logger.info("Vehículo eliminado: %s", placa)
        else:
            logger.warning("Intento de eliminar vehículo inexistente: %s", placa)
            raise ValueError("Vehículo no encontrado.")

    def vender(self, placa: str) -> None:
        for v in self.vehiculos:
            if v.placa == placa:
                if v.vendido:
                    logger.warning("Vehículo ya vendido: %s", placa)
                    raise ValueError("Vehículo ya fue vendido.")
                v.vendido = True
                self.guardar_datos()
                logger.info("Vehículo vendido: %s", placa)
                return
        logger.error("Vehículo no encontrado para vender: %s", placa)
        raise ValueError("Vehículo no encontrado.")

    def guardar_datos(self) -> None:
        with open(self.archivo, "w", encoding="utf-8") as f:
            json.dump([v.to_dict() for v in self.vehiculos], f, indent=4, ensure_ascii=False)
        logger.debug("Datos guardados en %s", self.archivo)

    def cargar_datos(self) -> None:
        if self.archivo.exists():
            try:
                with open(self.archivo, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.vehiculos = [Vehiculo.from_dict(d) for d in data]
                logger.info("Cargados %d vehículos desde %s", len(self.vehiculos), self.archivo)
            except Exception as e:
                logger.exception("Error cargando datos: %s", e)
                self.vehiculos = []

# --------------------------
# UI: ventanas y lógica
# --------------------------
class VentanaSimulacion(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Procesando compra...")
        self.geometry("320x160")
        self.resizable(False, False)
        self.config(bg="#111")
        tk.Label(self, text="Procesando compra...", bg="#111", fg="white", font=("Arial", 12)).pack(pady=10)
        self.progress = ttk.Progressbar(self, length=250, mode='indeterminate')
        self.progress.pack(pady=10)
        self.progress.start(10)
        self.after(2000, self.finalizar)

    def finalizar(self):
        self.progress.stop()
        messagebox.showinfo("¡Éxito!", "¡Compra realizada exitosamente!")
        self.destroy()

class VentanaCompra(tk.Toplevel):
    def __init__(self, parent, vehiculo: Vehiculo, inventario: Inventario):
        super().__init__(parent)
        self.title("Compra de Vehículo")
        self.geometry("360x260")
        self.vehiculo = vehiculo
        self.inventario = inventario
        self.config(padx=12, pady=12)
        tk.Label(self, text=f"Comprando: {vehiculo.marca} {vehiculo.modelo} ({vehiculo.anio})").pack(pady=6)
        tk.Label(self, text="Número de tarjeta (16 dígitos):").pack(anchor="w")
        self.tarjeta_entry = tk.Entry(self)
        self.tarjeta_entry.pack(fill="x")
        tk.Label(self, text="Fecha de vencimiento (MM/AA):").pack(anchor="w")
        self.fecha_entry = tk.Entry(self)
        self.fecha_entry.pack(fill="x")
        tk.Label(self, text="CVV (3 dígitos):").pack(anchor="w")
        self.cvv_entry = tk.Entry(self, show="*")
        self.cvv_entry.pack(fill="x", pady=(0,8))
        tk.Button(self, text="Comprar", command=self.realizar_compra, bg="#388e3c", fg="white").pack(pady=6)

    def validar_tarjeta(self, tarjeta: str) -> bool:
        return bool(re.fullmatch(r"\d{16}", tarjeta))

    def validar_fecha(self, fecha: str) -> bool:
        return bool(re.fullmatch(r"(0[1-9]|1[0-2])\/\d{2}", fecha))

    def validar_cvv(self, cvv: str) -> bool:
        return bool(re.fullmatch(r"\d{3}", cvv))

    def realizar_compra(self):
        tarjeta = self.tarjeta_entry.get().strip()
        fecha = self.fecha_entry.get().strip()
        cvv = self.cvv_entry.get().strip()
        if not self.validar_tarjeta(tarjeta):
            messagebox.showerror("Error", "Número de tarjeta inválido")
            return
        if not self.validar_fecha(fecha):
            messagebox.showerror("Error", "Fecha inválida. Formato MM/AA")
            return
        if not self.validar_cvv(cvv):
            messagebox.showerror("Error", "CVV inválido")
            return
        try:
            self.inventario.vender(self.vehiculo.placa)
            VentanaSimulacion(self)
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))

class ModoComprador(tk.Toplevel):
    def __init__(self, parent, inventario: Inventario):
        super().__init__(parent)
        self.title("Modo Comprador")
        self.geometry("700x520")
        self.inventario = inventario
        self.config(padx=10, pady=10)
        frame_top = tk.Frame(self)
        frame_top.pack(fill="x")
        tk.Label(frame_top, text="Filtro por marca (parcial):").pack(side="left")
        self.filtro = tk.Entry(frame_top)
        self.filtro.pack(side="left", padx=6, fill="x", expand=True)
        tk.Button(frame_top, text="Buscar", command=self.filtrar, bg="#1976d2", fg="white").pack(side="left")
        self.lista = scrolledtext.ScrolledText(self, width=90, height=20)
        self.lista.pack(pady=8)
        frame_bot = tk.Frame(self)
        frame_bot.pack(fill="x", pady=6)
        tk.Button(frame_bot, text="Comprar por placa", command=self.comprar, bg="#388e3c", fg="white").pack(side="left", padx=6)
        tk.Button(frame_bot, text="Calificar marca", command=self.calificar, bg="#ff9800", fg="white").pack(side="left", padx=6)
        tk.Button(frame_bot, text="Cerrar sesión", command=self.destroy, bg="#9e9e9e").pack(side="right")

        self.filtrar()

    def filtrar(self):
        marca = self.filtro.get().strip().lower()
        self.lista.delete(1.0, tk.END)
        for v in self.inventario.vehiculos:
            if not v.vendido and (marca in v.marca.lower() if marca else True):
                self.lista.insert(tk.END, f"{v.placa} | {v.marca} {v.modelo} | {v.anio} | ${v.precio}\n")

    def comprar(self):
        placa = simpledialog.askstring("Compra", "Ingrese la placa del vehículo:")
        if not placa:
            return
        vehiculos = [v for v in self.inventario.vehiculos if v.placa == placa and not v.vendido]
        if vehiculos:
            VentanaCompra(self, vehiculos[0], self.inventario)
        else:
            messagebox.showerror("Error", "Vehículo no disponible o placa inválida.")

    def calificar(self):
        marca = simpledialog.askstring("Calificación", "¿Qué marca desea calificar?")
        if not marca:
            return
        nota = simpledialog.askinteger("Nota", f"Ingrese una calificación para {marca} (1-5):", minvalue=1, maxvalue=5)
        if nota:
            messagebox.showinfo("Gracias", f"Gracias por calificar {marca} con {nota} estrellas.")

class ModoAdmin(tk.Toplevel):
    def __init__(self, parent, inventario: Inventario):
        super().__init__(parent)
        self.title("Modo Administrador")
        self.geometry("520x420")
        self.inventario = inventario
        self.config(padx=12, pady=12)
        tk.Button(self, text="Registrar vehículo", command=self.registrar, bg="#2e7d32", fg="white").pack(fill="x", pady=6)
        tk.Button(self, text="Consultar por placa", command=self.consultar, bg="#1976d2", fg="white").pack(fill="x", pady=6)
        tk.Button(self, text="Modificar vehículo", command=self.modificar, bg="#fbc02d", fg="white").pack(fill="x", pady=6)
        tk.Button(self, text="Eliminar vehículo", command=self.eliminar, bg="#d32f2f", fg="white").pack(fill="x", pady=6)
        tk.Button(self, text="Cerrar sesión", command=self.destroy, bg="#9e9e9e").pack(fill="x", pady=6)

    def registrar(self):
        try:
            placa = simpledialog.askstring("Registrar", "Placa:").strip()
            marca = simpledialog.askstring("Registrar", "Marca:").strip()
            modelo = simpledialog.askstring("Registrar", "Modelo:").strip()
            anio = simpledialog.askinteger("Registrar", "Año:")
            precio = simpledialog.askfloat("Registrar", "Precio:")
            if not placa or not marca or not modelo or not anio or not precio:
                messagebox.showerror("Error", "Todos los campos son obligatorios.")
                return
            self.inventario.registrar(Vehiculo(placa=placa, marca=marca, modelo=modelo, anio=anio, precio=precio))
            messagebox.showinfo("Éxito", "Vehículo registrado.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def consultar(self):
        placa = simpledialog.askstring("Consultar", "Placa:")
        if not placa:
            return
        resultado = [v for v in self.inventario.vehiculos if v.placa == placa]
        if resultado:
            v = resultado[0]
            messagebox.showinfo("Vehículo", f"{v.placa} - {v.marca} {v.modelo} ({v.anio}) ${v.precio}\nVendido: {v.vendido}")
        else:
            messagebox.showerror("No encontrado", "Vehículo no existe.")

    def modificar(self):
        placa = simpledialog.askstring("Modificar", "Placa del vehículo a modificar:")
        if not placa:
            return
        datos = {}
        datos['marca'] = simpledialog.askstring("Nuevo dato", "Nueva marca:") or None
        datos['modelo'] = simpledialog.askstring("Nuevo dato", "Nuevo modelo:") or None
        datos['anio'] = simpledialog.askinteger("Nuevo dato", "Nuevo año:") or None
        datos['precio'] = simpledialog.askfloat("Nuevo dato", "Nuevo precio:") or None
        try:
            self.inventario.modificar(placa, datos)
            messagebox.showinfo("Éxito", "Vehículo modificado.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def eliminar(self):
        placa = simpledialog.askstring("Eliminar", "Placa del vehículo a eliminar:")
        if not placa:
            return
        try:
            self.inventario.eliminar(placa)
            messagebox.showinfo("Eliminado", "Vehículo eliminado.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Sistema de Inventario de Vehículos")
        self.root.geometry("540x360")
        self.root.config(padx=12, pady=12)
        self.inventario = Inventario()
        tk.Label(root, text="Bienvenido al Sistema de Inventario", font=("Arial", 16)).pack(pady=12)
        tk.Button(root, text="Ingresar como ADMIN", command=self.login_admin, bg="#1e88e5", fg="white", width=30, height=2).pack(pady=8)
        tk.Button(root, text="Ingresar como CLIENTE", command=self.login_cliente, bg="#43a047", fg="white", width=30, height=2).pack(pady=8)
        tk.Button(root, text="Sembrar datos de ejemplo", command=self.seed_data).pack(pady=6)

    def login_admin(self):
        usuario = simpledialog.askstring("Admin", "Usuario:")
        contra = simpledialog.askstring("Admin", "Contraseña:", show="*")
        if usuario == ADMIN_USER and contra == ADMIN_PASS:
            ModoAdmin(self.root, self.inventario)
        else:
            messagebox.showerror("Error", "Credenciales incorrectas")

    def login_cliente(self):
        usuario = simpledialog.askstring("Cliente", "Nombre de cliente:")
        contra = simpledialog.askstring("Cliente", "Código cliente:", show="*")
        if usuario and contra:
            ModoComprador(self.root, self.inventario)
        else:
            messagebox.showerror("Error", "Debe ingresar ambos campos")

    def seed_data(self):
        # Añade algunos vehículos de ejemplo si el inventario está vacío
        if self.inventario.vehiculos:
            messagebox.showinfo("Info", "El inventario ya tiene datos.")
            return
        ejemplos = [
            Vehiculo("ABC123", "Toyota", "Corolla", 2018, 12000.0),
            Vehiculo("BCD234", "Honda", "Civic", 2019, 14000.0),
            Vehiculo("CDE345", "Nissan", "Sentra", 2017, 9000.0),
        ]
        for v in ejemplos:
            try:
                self.inventario.registrar(v)
            except Exception:
                pass
        messagebox.showinfo("Semilla", "Datos de ejemplo añadidos.")

def main():
    root = tk.Tk()
    app = App(root)
    root.mainloop()

if __name__ == "__main__":
    main()
