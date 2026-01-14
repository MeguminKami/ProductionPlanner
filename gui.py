# Standard library imports
import itertools
import json
import os
import threading
import time

# Third-party imports
from customtkinter import *
from datetime import datetime
import numpy as np
import pandas as pd
from PIL import Image

# Tkinter imports
import tkinter as tk
import tkinter.ttk as ttk
from tkinter import filedialog
from tkinter import messagebox
from tkinter import PhotoImage

# Project imports
from constants import *


class TopContainer(CTkFrame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(
            parent,
            height=100,
            fg_color=("gray90", "gray15"),
            *args,
            **kwargs
        )
        self.parent = parent

        # Pack the separator itself
        self.pack(fill="x", pady=(0, 5))

        # Add keenfinity icon to the left side
        try:
            self.keenfinity_icon = CTkImage(
                light_image=Image.open("assets/icons/keenfinity.png"),
                dark_image=Image.open("assets/icons/keenfinity.png"),
                size=(400, 50)
            )
            keenfinity_label = CTkLabel(
                self,
                image=self.keenfinity_icon,
                text="",
                width=400,
                height=50
            )
            keenfinity_label.place(relx=0.02, rely=0.5, anchor="w")

            # Calculate the space needed for the icon + 50px offset
            icon_width = 300
            icon_offset = 0.02  # 2% from left
            separation = 5

            # Calculate the available width for centering (as a proportion of total width)
            # The title will be centered in the space between (icon_width + separation) and the right edge
            title_label = CTkLabel(
                self,
                text="Planificador Automático de STP",
                font=CTkFont(size=22, weight="bold")
            )

            # This will center the title in the remaining space after the icon + separation
            def adjust_title_position(event):
                total_width = self.winfo_width()
                icon_space = icon_width + separation
                remaining_width = total_width - icon_space
                center_of_remaining = icon_space + (remaining_width / 2)
                relative_position = center_of_remaining / total_width
                title_label.place(relx=relative_position, rely=0.5, anchor="center")

            # Bind to configure event so it adjusts when window resizes
            self.bind("<Configure>", adjust_title_position)

            # Initial placement
            title_label.place(relx=0.6, rely=0.5, anchor="center")  # Initial estimate
        except Exception as e:
            # Fallback to centered title if icon fails to load
            title_label = CTkLabel(
                self,
                text="Planificador Automático de STP",
                font=CTkFont(size=22, weight="bold")
            )
            title_label.place(relx=0.5, rely=0.5, anchor="center")


class MainContainer(CTkFrame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, fg_color="transparent", *args, **kwargs)
        self.parent = parent
        self.pack(padx=10, pady=10, fill="both", expand=True)
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=5)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)

        # Create inputs frame on the left side
        self.inputs_frame = InputsContainer(self)

        # Create saved plans frame on the middle
        self.saved_plans_frame = SavedPlansContainer(self)

        # Create simulation frame in the right
        self.simulation_frame = SimulationContainer(self)


class InputsContainer(CTkFrame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, fg_color=BG_SECONDARY, *args, **kwargs)
        self.parent = parent
        self.grid(row=0, column=0, columnspan=2, padx=5, pady=5, sticky="new")
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Variables
        self.ops_inputs = []  # List to hold operator capacity inputs
        self._edit_mode = False
        self._edit_file = None
        self._edit_file_name = None

        # Data container for inputs
        self.data_container = CTkFrame(self, fg_color="transparent")
        self.data_container.grid(row=0, column=0, pady=5, padx=20, sticky="nsew")
        self.data_container.grid_columnconfigure(0, weight=1)
        self.data_container.grid_columnconfigure(1, weight=1)

        # Title label for inputs
        self.input_label = CTkLabel(self.data_container, text="🔍 Configurações do Plano",
                                    font=CTkFont(size=17, weight="bold"))
        self.input_label.grid(row=0, column=0, columnspan=2, padx=5, pady=20, sticky="w")

        # Mode Container
        self.mode_container = CTkFrame(self.data_container, fg_color="transparent")
        self.mode_container.grid(row=1, column=0, pady=5, padx=5, sticky="ew")

        self.mode_var = tk.BooleanVar(value=False)
        self.mode_switch = CTkSwitch(self.mode_container, text="Adicionar um Plano", variable=self.mode_var,
                                     command=self.toggle_mode)
        self.mode_switch.pack(side="left")

        # Edit file name
        self.edit_file_name_label = CTkLabel(self.data_container, text="")
        self.edit_file_name_label.grid(row=2, column=0, columnspan=2, padx=5, pady=5, sticky="w")

        # Month Input
        self.month_label = CTkLabel(self.data_container, text="📅 Mês:")
        self.month_label.grid(row=3, column=0, padx=5, pady=5, sticky="w")

        self.month_option = CTkOptionMenu(self.data_container, values=MONTHS_EXTENDED)
        self.month_option.set(MONTHS_EXTENDED[datetime.now().month - 1])
        self.month_option.grid(row=3, column=1, padx=5, pady=5, sticky="e")
        self.month = StringVar(value=MONTHS_EXTENDED[datetime.now().month - 1])

        # Year Input
        self.year_label = CTkLabel(self.data_container, text="🗓 Ano:")
        self.year_label.grid(row=4, column=0, padx=5, pady=5, sticky="w")
        cur_year = datetime.now().year
        years = [str(year) for year in range(cur_year, cur_year + 10)]

        self.year_option = CTkOptionMenu(self.data_container, values=years)
        self.year_option.set(str(cur_year))
        self.year_option.grid(row=4, column=1, padx=5, pady=5, sticky="e")

        # Quantity Input
        self.quantity_input = self._add_labeled_input("📦 Meta de produção mensal:", 5, padx=5,
                                                      placeholder="10000")

        # Family Input
        self.family_input = self._add_labeled_input("📦 Familia da peça:", 6, padx=5,
                                                    placeholder="Fire")

        # Line Input
        self.line_input = self._add_labeled_input("🏭 Linha de produção:", 7, padx=5,
                                                  placeholder="LXX")

        # Partnumber Input
        self.partnumber_input = self._add_labeled_input("🏷 Part Number:", 8, padx=5,
                                                        placeholder="XXX.XXX.XXX")

        # Operators Input
        self.ops_label = CTkLabel(self.data_container, text="👥 Máx. operadores por turno:")
        self.ops_label.grid(row=9, column=0, padx=5, pady=5, sticky="w")

        self.ops_option = CTkOptionMenu(self.data_container, values=[str(i) for i in range(1, 9)],
                                        command=self.create_ops_capacity)
        self.ops_option.set("8")
        self.ops_option.grid(row=9, column=1, padx=5, pady=5, sticky="e")

        # Save Button
        self.save_button = CTkButton(self.data_container, text="📥 Guardar Plano",
                                     command=self.save_plan)
        self.save_button.grid(row=10, column=1, columnspan=1, pady=10, padx=5, sticky="ew")

        # Import
        self.import_button = CTkButton(self.data_container, text="📄 Importar do Excel",
                                       command=self.save_plan)
        self.import_button.grid(row=10, column=0, columnspan=1, pady=10, padx=5, sticky="ew")

        # Operators capacity container
        self.ops_container = CTkFrame(self, fg_color="transparent")
        self.ops_container.grid(row=0, column=1, pady=5, padx=20, sticky="nsew")
        self.ops_container.grid_columnconfigure(0, weight=1)
        self.ops_container.grid_columnconfigure(1, weight=1)

        # Add the title for yield inputs section
        self.ops_title = CTkLabel(self.ops_container, text="🎯 Capacidade por número de operadores",
                                  font=CTkFont(size=17, weight="bold"))
        self.ops_title.grid(row=0, column=0, columnspan=2, padx=5, pady=20, sticky="w")

        # First time creation of the operators capacity inputs
        self.create_ops_capacity(self.ops_option.get())

    def _add_labeled_input(self, label_text, row, padx=10, placeholder=""):
        CTkLabel(self.data_container, text=label_text).grid(row=row, column=0, padx=padx, pady=5, sticky="w")
        entry = CTkEntry(self.data_container, fg_color=INPUT_FG, placeholder_text=placeholder)
        entry.grid(row=row, column=1, padx=padx, pady=5, sticky="e")
        return entry

    def create_ops_capacity(self, value):
        # Store the max operators value
        self.value = int(value)

        # Remove any existing yield inputs frame if it exists
        for widget in self.ops_container.winfo_children():
            if hasattr(widget, 'yield_frame_tag') and widget.yield_frame_tag:
                widget.destroy()

        # Create a new frame for yield inputs
        yield_frame = CTkFrame(self.ops_container, fg_color="transparent")
        yield_frame.yield_frame_tag = True
        yield_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=20, pady=(5, 5))

        # Create a grid frame for the input fields that expands to fill space
        grid_frame = CTkFrame(yield_frame, fg_color="transparent")
        grid_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Create the yield input fields in the grid
        self.ops_inputs = []
        for i in range(1, self.value + 1):
            row = i
            col_offset = 0 if self.value < 5 else 2

            CTkLabel(grid_frame, text=f"● {i} Operadores:").grid(
                row=row, column=0 + col_offset, padx=5, pady=2, sticky="e")
            e = CTkEntry(grid_frame, width=90, placeholder_text="capacidade", fg_color="transparent")
            e.grid(row=row, column=1 + col_offset, padx=5, pady=2)
            self.ops_inputs.append(e)

    def save_plan(self):
        # Check if all required fields are filled
        required_fields = {
            "quantity": self.quantity_input.get(),
            "family": self.family_input.get(),
            "line": self.line_input.get(),
            "partnumber": self.partnumber_input.get()
        }

        # Verify all fields are filled
        missing_fields = [field for field, value in required_fields.items() if not value]
        if missing_fields:
            messagebox.showerror("Erro", f"Por favor preencha os seguintes campos: {', '.join(missing_fields)}")
            return

        # Get capacities inputs
        ops_capacities = {}
        for i, entry in enumerate(self.ops_inputs):
            try:
                if entry.get():
                    ops_capacities[str(i + 1)] = float(entry.get())
                else:
                    messagebox.showerror("Erro", f"Por favor preencha a capacidade para {i + 1} operador(es)")
                    return
            except ValueError:
                messagebox.showerror("Erro", f"Valor inválido para {i + 1} operador(es)")
                return

        # Create the data structure
        plan_data = {
            "month": self.month_option.get(),
            "year": self.year_option.get(),
            "quantity": float(self.quantity_input.get()),
            "family": self.family_input.get(),
            "line": self.line_input.get(),
            "partnumber": self.partnumber_input.get(),
            "operator": int(self.ops_option.get()),
            "capacity": ops_capacities
        }

        # Create plans directory if it doesn't exist
        if not os.path.exists("plans"):
            os.makedirs("plans")

        # Generate filename
        filename = f"{self.year_option.get()}_{self.month_option.get()}_{self.line_input.get()}_{self.family_input.get()}_{self.partnumber_input.get()}.json"
        # Replace any characters that might be invalid in filenames
        filename = filename.replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_")
        filename = filename.replace("?", "_").replace("\"", "_").replace("<", "_").replace(">", "_").replace("|", "_")
        # Create the full file path
        filepath = os.path.join("plans", filename)

        if not self._edit_mode:
            if os.path.exists(filepath):
                if not messagebox.askyesno(
                        "Substituição de Plano",
                        f"O ficheiro '{filename}' já existe. Deseja substituí-lo?"
                ):
                    return

            # For the add mode
            try:
                # Write the data to the file
                with open(filepath, "w") as f:
                    json.dump(plan_data, f, indent=4)
                messagebox.showinfo("Sucesso", f"Plano guardado com sucesso: {filename}")

            except Exception as e:
                messagebox.showerror("Erro", f"Erro ao guardar o plano: {str(e)}")

        else:
            # For edit mode - ask if user wants to edit the file
            if messagebox.askyesno(
                    "Editar Plano",
                    f"Tem a certeza que deseja editar o plano '{self._edit_file_name}'?"
            ):
                try:
                    # Remove the old file
                    edit_filepath = os.path.join("plans", self._edit_file)
                    if edit_filepath and os.path.exists(edit_filepath):
                        os.remove(edit_filepath)

                    # Write the new data to the file
                    with open(filepath, "w") as f:
                        json.dump(plan_data, f, indent=4)
                    messagebox.showinfo("Sucesso", f"Plano editado com sucesso: {self._edit_file_name}")

                except Exception as e:
                    messagebox.showerror("Erro", f"Erro ao editar o plano: {str(e)}")

    def toggle_mode(self):
        self._edit_mode = bool(self.mode_var.get())
        self.update_mode_container()

    def update_mode_container(self):
        if self._edit_mode:
            if self._edit_file is not None:
                self.mode_switch.configure(text="Editar Plano", text_color="orange")
                self.edit_file_name_label.configure(text=f"{self._edit_file_name}")
                self.mode_var.set(True)
            else:
                self.mode_var.set(False)
        else:
            self.mode_switch.configure(text="Adicionar Plano", text_color="green")
            self.edit_file_name_label.configure(text="")
            self.mode_var.set(False)

    def _apply_plan_to_inputs(self, plan):

        # Inputs
        if plan.get("month"):
            self.month_option.set(plan["month"])
        if plan.get("year"):
            self.year_option.set(plan["year"])
        if plan.get("quantity") is not None:
            self.quantity_input.delete(0, "end")
            self.quantity_input.insert(0, str(plan["meta_producao"]))
        if plan.get("family") is not None:
            self.family_input.delete(0, "end")
            self.family_input.insert(0, plan["family"])
        if plan.get("line") is not None:
            self.line_input.delete(0, "end")
            self.line_input.insert(0, plan["line"])
        if plan.get("partnumber") is not None:
            self.partnumber_input.delete(0, "end")
            self.partnumber_input.insert(0, plan["partnumber"])

        # Operators
        try:
            # Updates the operators input option
            max_ops = int(plan.get("max_operadores", int(self.ops_option.get())))
            self.ops_option.set(str(max_ops))
            self.create_ops_capacity(str(max_ops))

            c = plan.get("capacidades", {})
            # Fill the operator capacities
            for i, entry in enumerate(self.ops_inputs, start=1):
                val = c.get(str(i), "")
                if val is not None:
                    entry.delete(0, "end")
                    entry.insert(0, str(val))

        except Exception:
            pass

    def _create_edit_file_name(self, plan):
        # Creates a human-readable file name based on the plan data
        year = plan.get("year", "")
        month = plan.get("month", "")
        line = plan.get("line", "")
        family = plan.get("family", "")
        partnumber = plan.get("partnumber", "")
        return " ".join([str(x) for x in [year, month, line, family, partnumber] if x])

    def load_plan(self, plan):
        # Function called by SavedPlansContainer to load a plan into the inputs--
        self._edit_file = plan.get("__file__", None)
        self._edit_file_name = self._create_edit_file_name(plan)
        self._edit_mode = True
        self._apply_plan_to_inputs(plan)
        self.update_mode_container()
        messagebox.showinfo("Plano Carregado", f"O plano '{self._edit_file_name}' foi carregado com sucesso.")


class SavedPlansContainer(CTkFrame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, fg_color=BG_SECONDARY, *args, **kwargs)
        self.parent = parent
        self.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="nsew")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Loads and stores saved plans
        self.saved_plans_hierarchy = self._load_saved_plans()
        self.widget_refs = {}
        self.expanded = {
            "month": {},
            "line": {},
            "family": {},
        }

        # Drag and drop data structure
        self._drag_data = {
            "active": False,
            "class_type": None,
            "payload": None,
            "ghost": None
        }

        # Title
        self.title = CTkLabel(self, text="📁 Planos de Produção Guardados", font=CTkFont(size=17, weight="bold"))
        self.title.grid(row=0, column=0, columnspan=2, pady=(10, 5), padx=20, sticky="w")

        # Scrollable frame for saved plans
        self.scroll = CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=(0, 10), pady=10)

        # Icon loading
        self._try_load_icons()

        # Builds the saved plans tree widget
        self._build_month_rows()

    def _load_saved_plans(self):
        plans_hierarchy = {}
        plans_dir = "plans"
        if not os.path.exists(plans_dir):
            os.makedirs(plans_dir)
            return plans_hierarchy

        for fname in os.listdir(plans_dir):
            if not fname.endswith(".json"):
                continue
            try:
                fpath = os.path.join(plans_dir, fname)
                with open(fpath, "r") as f:
                    plan = json.load(f)
                plan["__file__"] = fpath  # << store file path

                month = plan.get("month", "Unknown")
                year = plan.get("year", "Unknown")
                month_year = f"{month} {year}"
                line = plan.get("line", "Unknown")
                family = plan.get("family", "Unknown")
                partnumber = plan.get("partnumber", "Unknown")

                plans_hierarchy \
                    .setdefault(month_year, {}) \
                    .setdefault(line, {}) \
                    .setdefault(family, {})[partnumber] = plan
            except Exception as e:
                print(f"Error loading plan {fname}: {e}")

        return plans_hierarchy

    def _try_load_icons(self):
        self.delete_icon = None
        self.add_icon = None
        self.edit_icon = None
        try:
            self.delete_icon = CTkImage(
                light_image=Image.open("assets/icons/delete.png"),
                dark_image=Image.open("assets/icons/delete.png"),
                size=(16, 16)
            )
        except Exception:
            pass
        try:
            self.add_icon = CTkImage(
                light_image=Image.open("assets/icons/add.png"),
                dark_image=Image.open("assets/icons/add.png"),
                size=(16, 16)
            )
        except Exception:
            pass
        try:
            self.edit_icon = CTkImage(
                light_image=Image.open("assets/icons/edit.png"),
                dark_image=Image.open("assets/icons/edit.png"),
                size=(16, 16)
            )
        except Exception:
            pass

    # Build tree widget for saved plans
    def _build_month_rows(self):
        # Sort by Year-Month if possible
        def sort_key(k):
            try:
                month_name, year = k.split()
                return f"{year}-{MONTHS_KEY.get(month_name, '13')}"
            except Exception:
                return f"9999-99"

        for my in sorted(self.saved_plans_hierarchy.keys(), key=sort_key, reverse=True):
            self._build_month_row(my, len(self.saved_plans_hierarchy[my]))

    def _build_month_row(self, month_year, number):
        frame = CTkFrame(self.scroll, corner_radius=8, fg_color=ELEMENT_PRIMARY)
        frame.pack(fill="x", padx=6, pady=4)

        header = CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=4)

        expanded = self.expanded["month"].get(month_year, False)
        arrow = CTkLabel(header, text=("▼" if expanded else "▶"), width=20)
        arrow.pack(side="left", padx=4)

        n = len(self.saved_plans_hierarchy.get(month_year, {}))
        label = CTkLabel(header, text=f"📅 {month_year} ({n})", anchor="w")
        label.pack(side="left", fill="x", expand=True)

        add_btn = CTkButton(header, image=self.add_icon, text="", width=24, height=24,
                            fg_color="transparent", hover_color=HOVER_LIGHT,
                            command=lambda: self._add_to_simulation("month", {"month_year": month_year}))
        add_btn.pack(side="right", padx=2)

        delete_btn = CTkButton(header, image=self.delete_icon, text="", width=24, height=24,
                               fg_color="transparent", hover_color=HOVER_LIGHT,
                               command=lambda: self._delete_month(month_year))
        delete_btn.pack(side="right", padx=2)

        # Expand or retract on click
        for w in (arrow, label, header):
            w.bind("<Button-1>", lambda e, my=month_year: self._toggle_month(my))

        # Children container
        container = CTkFrame(frame, fg_color="transparent")
        self.widget_refs[f"month_container::{month_year}"] = container

        if expanded:
            container.pack(fill="x", padx=26, pady=(0, 6))
            if not getattr(container, "_built", False):
                self._build_lines(container, month_year)

    def _build_lines(self, parent, month_year):
        parent._built = True
        lines = sorted(self.saved_plans_hierarchy.get(month_year, {}).keys())
        for line in lines:
            self._build_line_row(parent, month_year, line)

    def _build_line_row(self, parent, month_year, line):
        frame = CTkFrame(parent, corner_radius=6, fg_color=ELEMENT_SECONDARY)
        frame.pack(fill="x", padx=4, pady=3)

        header = CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", padx=6, pady=2)

        key = (month_year, line)
        expanded = self.expanded["line"].get(key, False)
        arrow = CTkLabel(header, text=("▼" if expanded else "▶"), width=20)
        arrow.pack(side="left", padx=4)

        n = len(self.saved_plans_hierarchy.get(month_year, {}).get(line, {}))
        label = CTkLabel(header, text=f"🏭 {line} ({n})", anchor="w")
        label.pack(side="left", fill="x", expand=True)

        add_btn = CTkButton(header, image=self.add_icon, text="", width=24, height=24,
                            fg_color="transparent", hover_color=HOVER_LIGHT,
                            command=lambda: self._add_to_simulation("line", {"month_year": month_year, "line": line}))
        add_btn.pack(side="right", padx=2)

        delete_btn = CTkButton(header, image=self.delete_icon, text="", width=24, height=24,
                               fg_color="transparent", hover_color=HOVER_LIGHT,
                               command=lambda: self._delete_line(month_year, line))
        delete_btn.pack(side="right", padx=2)

        for w in (arrow, label, header):
            w.bind("<Button-1>", lambda e, my=month_year, l=line: self._toggle_line(my, l))

        container = CTkFrame(frame, fg_color="transparent")
        self.widget_refs[f"line_container::{month_year}::{line}"] = container

        if expanded:
            container.pack(fill="x", padx=22, pady=(0, 6))
            if not getattr(container, "_built", False):
                self._build_families(container, month_year, line)

    def _build_families(self, parent, month_year, line):
        parent._built = True
        families = sorted(self.saved_plans_hierarchy.get(month_year, {}).get(line, {}).keys())
        for family in families:
            self._build_family_row(parent, month_year, line, family)

    def _build_family_row(self, parent, month_year, line, family):
        frame = CTkFrame(parent, corner_radius=6, fg_color=ELEMENT_TERTIARY)
        frame.pack(fill="x", padx=4, pady=2)

        header = CTkFrame(frame, fg_color="transparent")
        header.pack(fill="x", padx=6, pady=2)

        key = (month_year, line, family)
        expanded = self.expanded["family"].get(key, False)
        arrow = CTkLabel(header, text=("▼" if expanded else "▶"), width=20)
        arrow.pack(side="left", padx=4)

        n = len(self.saved_plans_hierarchy.get(month_year, {}).get(line, {}).get(family, {}))
        label = CTkLabel(header, text=f"🔖 {family} ({n})", anchor="w")
        label.pack(side="left", fill="x", expand=True)

        add_btn = CTkButton(header, image=self.add_icon, text="", width=24, height=24,
                            fg_color="transparent", hover_color=HOVER_LIGHT,
                            command=lambda: self._add_to_simulation("family", {"month_year": month_year, "line": line,
                                                                               "family": family}))
        add_btn.pack(side="right", padx=2)

        delete_btn = CTkButton(header, image=self.delete_icon, text="", width=24, height=24,
                               fg_color="transparent", hover_color=HOVER_LIGHT,
                               command=lambda: self._delete_family(month_year, line, family))
        delete_btn.pack(side="right", padx=2)

        for w in (arrow, label, header):
            w.bind("<Button-1>", lambda e, my=month_year, l=line, g=family: self._toggle_family(my, l, g))

        container = CTkFrame(frame, fg_color="transparent")
        self.widget_refs[f"family_container::{month_year}::{line}::{family}"] = container

        if expanded:
            container.pack(fill="x", padx=18, pady=(0, 6))
            if not getattr(container, "_built", False):
                self._build_plans(container, month_year, line, family)

    def _build_plans(self, parent, month_year, line, family):
        parent._built = True
        plans = self.saved_plans_hierarchy.get(month_year, {}).get(line, {}).get(family, {})
        for plan, data in sorted(plans.items()):
            row = CTkFrame(parent, corner_radius=6, fg_color=ELEMENT_QUATERNARY)
            row.pack(fill="x", padx=6, pady=2)

            header = CTkFrame(row, fg_color="transparent")
            header.pack(fill="x", padx=6, pady=2)

            label = CTkLabel(header, text=f"🏷 {plan}", anchor="w")
            label.pack(side="left", fill="x", expand=True)

            add_btn = CTkButton(header, image=self.add_icon, text="", width=24, height=24,
                                fg_color="transparent", hover_color=HOVER_LIGHT,
                                command=lambda: self._add_to_simulation("family",
                                                                        {"month_year": month_year, "line": line,
                                                                         "family": family, "plan": plan}))
            add_btn.pack(side="right", padx=2)

            delete_btn = CTkButton(header, image=self.delete_icon, text="", width=24, height=24,
                                   fg_color="transparent", hover_color=HOVER_LIGHT,
                                   command=lambda: self._delete_plan(data))
            delete_btn.pack(side="right", padx=2)

            edit_btn = CTkButton(header, image=self.edit_icon, text="", width=24, height=24,
                                 fg_color="transparent", hover_color=HOVER_LIGHT,
                                 command=lambda p=data: self.parent.inputs_frame.load_plan(p))
            edit_btn.pack(side="right", padx=2)

    # Expand or Retract on click
    def _toggle_month(self, month_year):
        cur = self.expanded["month"].get(month_year, False)
        self.expanded["month"][month_year] = not cur
        container = self.widget_refs.get(f"month_container::{month_year}")
        if not container:
            return
        # update arrow
        header = container.master.winfo_children()[0]
        arrow = header.winfo_children()[0]
        arrow.configure(text=("▼" if not cur else "▶"))
        if not cur:
            container.pack(fill="x", padx=26, pady=(0, 6))
            if not getattr(container, "_built", False):
                self._build_lines(container, month_year)
        else:
            container.pack_forget()

    def _toggle_line(self, month_year, line):
        key = (month_year, line)
        cur = self.expanded["line"].get(key, False)
        self.expanded["line"][key] = not cur
        container = self.widget_refs.get(f"line_container::{month_year}::{line}")
        header = container.master.winfo_children()[0]
        header.winfo_children()[0].configure(text=("▼" if not cur else "▶"))
        if not cur:
            container.pack(fill="x", padx=22, pady=(0, 6))
            if not getattr(container, "_built", False):
                self._build_families(container, month_year, line)
        else:
            container.pack_forget()

    def _toggle_family(self, month_year, line, family):
        key = (month_year, line, family)
        cur = self.expanded["family"].get(key, False)
        self.expanded["family"][key] = not cur
        container = self.widget_refs.get(f"family_container::{month_year}::{line}::{family}")
        header = container.master.winfo_children()[0]
        header.winfo_children()[0].configure(text=("▼" if not cur else "▶"))
        if not cur:
            container.pack(fill="x", padx=18, pady=(0, 6))
            if not getattr(container, "_built", False):
                self._build_plans(container, month_year, line, family)
        else:
            container.pack_forget()

    # Interaction with simulation container
    def _add_to_simulation(self, plan, key):
        if hasattr(self.parent, "simulation_frame") and hasattr(self.parent.simulation_frame,
                                                                "update_simulation_frame"):
            self.parent.simulation_frame.update_simulation_frame(plan, key)

    # Delete functions
    def _delete_month(self, month_year):
        n = self._count_plans_under(month_year=month_year)
        if not self._confirm_delete("Eliminar mês", f"o mês {month_year}", n):
            return
        files = self._files_under(month_year=month_year)
        errors = self._delete_files(files)
        self._reload_from_disk()
        self._refresh_months()
        self._post_delete_feedback(len(files) - len(errors), errors)

    def _delete_line(self, month_year, line):
        n = self._count_plans_under(month_year=month_year, line=line)
        if not self._confirm_delete("Eliminar linha", f"a linha '{line}' em {month_year}", n):
            return
        files = self._files_under(month_year=month_year, line=line)
        errors = self._delete_files(files)
        self._reload_from_disk()
        self._refresh_months()
        self._post_delete_feedback(len(files) - len(errors), errors)

    def _delete_family(self, month_year, line, family):
        n = self._count_plans_under(month_year=month_year, line=line, family=family)
        if not self._confirm_delete("Eliminar familia", f"a familia '{family}' na linha '{line}' ({month_year})", n):
            return
        files = self._files_under(month_year=month_year, line=line, family=family)
        errors = self._delete_files(files)
        self._reload_from_disk()
        self._refresh_months()
        self._post_delete_feedback(len(files) - len(errors), errors)

    def _delete_plan(self, plan_data):
        pn = plan_data.get("partnumber", "PN")
        my = f"{plan_data.get('month', '')} {plan_data.get('year', '')}".strip()
        n = 1
        if not self._confirm_delete("Eliminar plano", f"o plano '{pn}' ({my})", n):
            return
        files = self._files_under(plan_data=plan_data)
        errors = self._delete_files(files)
        self._reload_from_disk()
        self._refresh_months()
        self._post_delete_feedback(len(files) - len(errors), errors)

    def _reload_from_disk(self):
        """Reload hierarchy from disk after destructive ops."""
        self.saved_plans_hierarchy = self._load_saved_plans()

    def _get_node(self, month_year=None, line=None, family=None):
        """Return the subtree dict at the requested level (or {} if missing)."""
        node = self.saved_plans_hierarchy
        if month_year is not None:
            node = node.get(month_year, {})
        if line is not None:
            node = node.get(line, {})
        if family is not None:
            node = node.get(family, {})
        return node

    def _collect_plans_in_node(self, node) -> list:
        """Return a flat list of plan dicts (leaf nodes with '__file__')."""
        out = []
        if not isinstance(node, dict) or not node:
            return out
        # If this node is the PN level: values are plan dicts
        sample = next(iter(node.values()))
        if isinstance(sample, dict) and ("__file__" in sample or "partnumber" in sample):
            out.extend(node.values())
            return out
        # Otherwise recurse
        for v in node.values():
            out.extend(self._collect_plans_in_node(v))
        return out

    def _count_plans_under(self, month_year=None, line=None, family=None, plan_data=None) -> int:
        if plan_data is not None:
            return 1
        node = self._get_node(month_year, line, family)
        return len(self._collect_plans_in_node(node))

    def _files_under(self, month_year=None, line=None, family=None, plan_data=None) -> list:
        if plan_data is not None:
            fp = plan_data.get("__file__")
            return [fp] if fp else []
        node = self._get_node(month_year, line, family)
        return [p.get("__file__") for p in self._collect_plans_in_node(node) if p.get("__file__")]

    def _confirm_delete(self, title, element_text, nplans) -> bool:
        plural = "plano" if nplans == 1 else "planos"
        msg = f"Tem a certeza que quer apagar {element_text}?\n\nIsto irá apagar {nplans} {plural} do disco."
        return messagebox.askyesno(title, msg)

    def _delete_files(self, files: list) -> list:
        """Delete files; return list of (path, error) for failures."""
        errors = []
        for path in files:
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except Exception as e:
                errors.append((path, str(e)))
        return errors

    def _post_delete_feedback(self, deleted_count: int, errors: list):
        if errors:
            details = "\n".join(f"• {p} — {err}" for p, err in errors[:6])  # cap on lines
            messagebox.showwarning(
                "Aviso",
                f"Foram apagados {deleted_count} ficheiro(s), mas alguns falharam:\n\n{details}"
            )
        else:
            messagebox.showinfo("Eliminação concluída", f"Foram apagados {deleted_count} ficheiro(s).")

    # Update view
    def _refresh_months(self):
        # nuke and rebuild months only (children are lazy)
        for w in self.scroll.winfo_children():
            w.destroy()
        self.widget_refs.clear()
        self._build_month_rows()


class SimulationContainer(CTkFrame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, fg_color=BG_SECONDARY, *args, **kwargs)
        self.parent = parent
        self.grid(row=0, column=2, rowspan=2, padx=5, pady=5, sticky="nsew")
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Variables
        self.simulation_plan = None
        self.simulation_element = None
        self.simulation_mode = None

        # Title
        self.title = CTkLabel(self, text="🛠 Configurações de Simulação", font=CTkFont(weight="bold"))
        self.title.grid(row=0, column=0, columnspan=2, pady=(10, 5), padx=20, sticky="w")

        # Parameters selection frame
        self.config_frame = CTkFrame(self, fg_color="transparent")
        self.config_frame.grid(row=1, column=0, columnspan=2, padx=20, pady=5, sticky="ew")
        self.config_frame.grid_columnconfigure(0, weight=0)  # labels
        self.config_frame.grid_columnconfigure(1, weight=1)  # inputs

        # Simulation mode
        CTkLabel(self.config_frame, text="📋 Modo de simulação:", anchor="e").grid(
            row=0, column=0, padx=(0, 10), pady=5, sticky="e"
        )
        self.simulation_mode = CTkOptionMenu(self.config_frame,
                                             values=["Fastest Schedule", "N Day Schedule"],
                                             command=self.update_simulation_mode)
        self.simulation_mode.set("N Day Schedule")
        self.simulation_mode.grid(row=0, column=1, pady=5, sticky="ew")

        # Days input
        self.ndays_input = self._add_labeled_input("📅 Número de dias no mês:", 1, placeholder="")

        # Downtime input
        self.downtime_input = self._add_labeled_input("⚠️ Tempo de paragem (h):", 2, placeholder="0")

        # Simulation period info frame
        self.simulation_info_frame = CTkFrame(self)
        self.rowconfigure(2, weight=1)
        self.simulation_info_frame.grid(row=2, column=0, columnspan=2, pady=5, padx=20,
                                        sticky="nsew")
        self.update_simulation_frame()

        # Calculate Plan button directly under plan settings
        self.calculate_button = CTkButton(self, text="🧮 Calcular Plano",
                                          command=self.run_simulation)
        self.calculate_button.grid(row=3, column=0, columnspan=2, pady=(5, 10), padx=20, sticky="ew")

    def _add_labeled_input(self, label_text, row, container=None, padx=0, placeholder=""):
        if container is None:
            container = self.config_frame
        CTkLabel(container, text=label_text, anchor="e").grid(
            row=row, column=0, padx=(0, 10) if padx == 0 else padx, pady=5, sticky="e"
        )
        entry = CTkEntry(container, fg_color=INPUT_FG, placeholder_text=placeholder)
        entry.grid(row=row, column=1, padx=0 if padx == 0 else padx, pady=5, sticky="ew")
        return entry

    def update_simulation_mode(self, value):
        self.simulation_mode = value

    def update_simulation_frame(self, plan=None, element=None):
        # Persist selection
        self.simulation_plan = plan
        self.simulation_element = element or {}

        # Clear existing content
        for w in self.simulation_info_frame.winfo_children():
            w.destroy()

        # Friendly placeholder when nothing yet selected
        if not plan:
            CTkLabel(
                self.simulation_info_frame,
                text=("Escolha um mes, uma linha, uma familia ou um partnumber para simular.\n"
                      "Utilize os botões [+] nos planos de produção guardados."),
                fg_color=BG_QUATERNARY,
                corner_radius=6,
                height=100
            ).pack(fill="both", expand=True, padx=0, pady=0)
            return

        # Normalize selection kind (SavedPlansContainer sends lowercase)
        kind = (plan or "").strip().lower()

        # Use the already-loaded hierarchy (Month → Line → Family → PN)
        hierarchy = getattr(self.parent.saved_plans_frame, "saved_plans_hierarchy",
                            {})  # :contentReference[oaicite:1]{index=1}

        # Unpack keys safely
        month_year = self.simulation_element.get("month_year")
        line = self.simulation_element.get("line")
        family = self.simulation_element.get("family")
        pn = self.simulation_element.get(
            "plan")  # at PN level, SavedPlansContainer passes {"plan": "<PN>"}  :contentReference[oaicite:2]{index=2}

        # Common scrollable container for the summary
        info = CTkScrollableFrame(self.simulation_info_frame, fg_color="transparent")
        info.pack(fill="both", expand=True, padx=5, pady=5)

        # -------- MONTH --------
        if kind == "month" and month_year:
            month_node = hierarchy.get(month_year, {})

            # Header
            CTkLabel(info, text=f"📅 {month_year}", font=CTkFont(size=16, weight="bold")).pack(fill="x", padx=5,
                                                                                              pady=(4, 6))

            # Stats
            n_lines = len(month_node)
            n_families = sum(len(month_node[ln]) for ln in month_node)
            n_plans = sum(len(month_node[ln][fam]) for ln in month_node for fam in month_node[ln])
            CTkLabel(info, text=f"📊 {n_lines} linhas | {n_families} famílias | {n_plans} planos").pack(fill="x", padx=5,
                                                                                                       pady=2)

            CTkFrame(info, height=1, fg_color=("gray70", "gray30")).pack(fill="x", padx=8, pady=8)

            # Per-line overview
            for ln in sorted(month_node.keys()):
                fam_node = month_node[ln]
                n_f = len(fam_node)
                n_p = sum(len(fam_node[f]) for f in fam_node)

                CTkLabel(info, text=f"🏭 Linha: {ln}  —  {n_f} famílias · {n_p} planos",
                         font=CTkFont(weight="bold")).pack(fill="x", padx=5, pady=(6, 2))

                # Compact list Family → PNs (preview up to 8)
                for f in sorted(fam_node.keys()):
                    pns = sorted(fam_node[f].keys())
                    preview = ", ".join(pns[:8]) + (", …" if len(pns) > 8 else "")
                    CTkLabel(info, text=f"   🔖 {f}  →  {preview}").pack(fill="x", padx=10, pady=1)

        # -------- LINE --------
        elif kind == "line" and month_year and line:
            month_node = hierarchy.get(month_year, {})
            fam_node = month_node.get(line, {})

            CTkLabel(info, text=f"🏭 Linha: {line} — {month_year}",
                     font=CTkFont(size=16, weight="bold")).pack(fill="x", padx=5, pady=(4, 6))

            num_families = len(fam_node)
            total_plans = sum(len(fam_node[f]) for f in fam_node)
            CTkLabel(info, text=f"📊 {num_families} famílias | {total_plans} planos").pack(fill="x", padx=5, pady=2)

            CTkFrame(info, height=1, fg_color=("gray70", "gray30")).pack(fill="x", padx=8, pady=8)

            # Families and their PNs
            for f in sorted(fam_node.keys()):
                CTkLabel(info, text=f"🔖 Família: {f}", font=CTkFont(weight="bold")).pack(fill="x", padx=6, pady=(6, 2))
                for pn_key in sorted(fam_node[f].keys()):
                    row = CTkFrame(info, corner_radius=6, fg_color=ELEMENT_QUATERNARY)
                    row.pack(fill="x", padx=10, pady=2)
                    CTkLabel(row, text=f"🏷 {pn_key}", anchor="w").pack(side="left", padx=8, pady=6)

        # -------- FAMILY (or PN when 'plan' present) --------
        elif kind == "family" and month_year and line and family:
            fam_node = hierarchy.get(month_year, {}).get(line, {}).get(family, {})

            # PN selected under family?
            if pn:
                plan_dict = fam_node.get(pn, {})

                # Header with full breadcrumb
                CTkLabel(info,
                         text=f"🏷 P/N: {pn} — 🔖 {family} — 🏭 {line} — 📅 {month_year}",
                         font=CTkFont(size=16, weight="bold")).pack(fill="x", padx=5, pady=(4, 6))

                if not plan_dict:
                    CTkLabel(info, text="(Plano não encontrado no disco)").pack(fill="x", padx=5, pady=6)
                    return

                # Quick facts from new plan schema (quantity/operator/capacity)  :contentReference[oaicite:3]{index=3}
                qty = plan_dict.get("quantity")
                max_ops = plan_dict.get("operator")
                caps = plan_dict.get("capacity", {}) or {}

                CTkLabel(info, text=f"🎯 Meta mensal: {qty}").pack(fill="x", padx=5, pady=2)
                CTkLabel(info, text=f"👥 Máx. operadores: {max_ops}").pack(fill="x", padx=5, pady=2)

                CTkLabel(info, text="⚙️ Capacidades (peças/h):").pack(fill="x", padx=5, pady=(8, 2))
                cap_bar = CTkFrame(info, fg_color="transparent")
                cap_bar.pack(fill="x", padx=8, pady=2)
                for k in sorted(caps, key=lambda x: int(x) if str(x).isdigit() else x):
                    chip = CTkFrame(cap_bar, corner_radius=6, fg_color=ELEMENT_QUATERNARY)
                    chip.pack(side="left", padx=4, pady=4)
                    CTkLabel(chip, text=f"{k} → {caps[k]}", anchor="w").pack(padx=8, pady=4)

            else:
                # Only family selected: list PNs
                CTkLabel(info,
                         text=f"🔖 Família: {family} — 🏭 {line} — 📅 {month_year}",
                         font=CTkFont(size=16, weight="bold")).pack(fill="x", padx=5, pady=(4, 6))

                CTkLabel(info, text=f"📊 {len(fam_node)} planos").pack(fill="x", padx=5, pady=2)
                CTkFrame(info, height=1, fg_color=("gray70", "gray30")).pack(fill="x", padx=8, pady=8)

                for pn_key in sorted(fam_node.keys()):
                    row = CTkFrame(info, corner_radius=6, fg_color=ELEMENT_QUATERNARY)
                    row.pack(fill="x", padx=10, pady=2)
                    CTkLabel(row, text=f"🏷 {pn_key}", anchor="w").pack(side="left", padx=8, pady=6)

        # -------- Fallback --------
        else:
            CTkLabel(info, text="Não foi possível mostrar a seleção. Verifiquem o mês/linha/família/PN.").pack(
                fill="x", padx=5, pady=6
            )


    def run_simulation(self):
        messagebox.showinfo("Info", "Função ainda não implementada.")


class SettingsWindowButton(CTkFrame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, fg_color="transparent", *args, **kwargs)
        self.parent = parent
        self.place(relx=1.0, rely=0, anchor="ne", x=-10, y=10)

        try:
            self.settings_icon_img = CTkImage(
                light_image=Image.open("assets/icons/settings.png"),
                dark_image=Image.open("assets/icons/settings.png"),
                size=(24, 24)
            )
            self.settings_btn = CTkButton(
                self,
                image=self.settings_icon_img,
                text="",
                fg_color="transparent",
                hover_color=("#CCCCCC", "#333333"),
                width=30,
                height=30,
                corner_radius=8,
                command=self.open_settings
            )
            self.settings_btn.pack()
        except Exception as e:
            print(f"Could not load settings icon: {e}")

    def open_settings(self):
        if self.parent.settings_window is None:
            self.parent.settings_window = SettingsWindow(self.parent)
        else:
            self.parent.settings_window.destroy()
            self.parent.settings_window = None


class SettingsWindow(CTkToplevel):

    def __init__(self, parent):
        super().__init__(parent)

        # Get parent reference
        self.parent = parent

        # Initialize window properties
        self.title("Settings")
        self.transient(parent)
        self.grab_set()
        self.input_fg_color = ("#F9F9FA", "#343638")

        # Center the window relative to parent
        x = parent.winfo_x() + (parent.winfo_width() - SETTINGS_WIDTH) // 2
        y = parent.winfo_y() + (parent.winfo_height() - SETTINGS_HEIGHT) // 2
        self.geometry(f"{SETTINGS_WIDTH}x{SETTINGS_HEIGHT}+{x}+{y}")
        self.resizable(False, False)

        # Track expanded sections
        self.expanded = {
            "shift_times": False,
            "resolution": False
        }

        # Create main container frame
        main_frame = CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Create scrollable content frame
        self.content_frame = CTkScrollableFrame(main_frame, width=330, height=280)
        self.content_frame.pack(fill="both", expand=True)

        # Create settings rows
        self.create_settings()

    def create_settings(self):
        # Clear existing widgets
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # Create section rows with alternating colors
        self.create_section("⏱ Tempo dos Turnos", "shift_times", 0, self.toggle_shift_times)
        self.create_section("🖥 Resolução de Ecrã", "resolution", 1, self.toggle_resolutions)

    def create_section(self, title, section_id, index, command):

        # Create row frame with fixed height to prevent layout shifts
        row_frame = CTkFrame(self.content_frame, fg_color=("#2B2B2B", "#1E1E1E"), height=40)
        row_frame.pack(fill="x", pady=1)
        row_frame.pack_propagate(False)  # Prevent children from changing frame size

        # Create label with fixed width/height
        label = CTkLabel(row_frame, text=title, font=("Arial", 14), anchor="w", padx=10)
        label.pack(side="left", fill="x", expand=True, pady=8, padx=8)

        # Create arrow indicator
        arrow = "▼" if self.expanded[section_id] else "▶"
        arrow_label = CTkLabel(row_frame, text=arrow, font=("Arial", 14), width=20)
        arrow_label.pack(side="right", padx=8)

        # Bind hover events - simplified to prevent layout shifts
        def on_enter(e):
            label.configure(text_color=("#3B8ED0", "#1F6AA5"))
            row_frame.configure(cursor="hand2")

        def on_leave(e):
            label.configure(text_color=("gray90", "gray90"))
            row_frame.configure(cursor="")

        # Bind events
        for element in [row_frame, label, arrow_label]:
            element.bind("<Enter>", on_enter)
            element.bind("<Leave>", on_leave)
            element.bind("<Button-1>", lambda e, cmd=command: cmd())  # Fix potential lambda capture issue

        # If section is expanded, show its content
        if self.expanded[section_id]:
            if section_id == "shift_times":
                self.create_shift_times_content()
            if section_id == "resolution":
                self.create_resolutions_content()

    def toggle_shift_times(self):
        self.expanded["shift_times"] = not self.expanded["shift_times"]
        self.create_settings()

    def create_shift_times_content(self):
        # Content frame
        content_frame = CTkFrame(self.content_frame, fg_color=("#333333", "#262626"))
        content_frame.pack(fill="x")

        # Shift time entries
        entries_frame = CTkFrame(content_frame, fg_color="transparent")
        entries_frame.pack(fill="x", pady=8, padx=8)

        # T1 Shift time
        CTkLabel(entries_frame, text="️⏱️ Turno T1 (h):").grid(row=0, column=0, padx=8, pady=4, sticky="e")
        self.t1_entry = CTkEntry(entries_frame, width=80, fg_color=self.input_fg_color)
        self.t1_entry.grid(row=0, column=1, padx=8, pady=4)
        self.t1_entry.insert(0, str(self.parent.shift_times.get("T1", 8)))

        # T2 Shift time
        CTkLabel(entries_frame, text="⏱️ Turno T2 (h):").grid(row=1, column=0, padx=8, pady=4, sticky="e")
        self.t2_entry = CTkEntry(entries_frame, width=80, fg_color=self.input_fg_color)
        self.t2_entry.grid(row=1, column=1, padx=8, pady=4)
        self.t2_entry.insert(0, str(self.parent.shift_times.get("T2", 8)))

        # T3 Shift time
        CTkLabel(entries_frame, text="⏱️ Turno T3 (h)").grid(row=2, column=0, padx=8, pady=4, sticky="e")
        self.t3_entry = CTkEntry(entries_frame, width=80, fg_color=self.input_fg_color)
        self.t3_entry.grid(row=2, column=1, padx=8, pady=4)
        self.t3_entry.insert(0, str(self.parent.shift_times.get("T3", 8)))

        # Buttons
        btn_frame = CTkFrame(content_frame, fg_color="transparent")
        btn_frame.pack(fill="x", pady=8, padx=8)

        CTkButton(btn_frame, text="Close", command=self.toggle_shift_times, width=80).pack(side="left", padx=8)
        CTkButton(btn_frame, text="Apply", command=self.save_shift_times, width=80).pack(side="right", padx=8)

    def save_shift_times(self):
        try:
            t1_time = float(self.t1_entry.get())
            t2_time = float(self.t2_entry.get())
            t3_time = float(self.t3_entry.get())

            # Update parent's shift times
            self.parent.shift_times = {
                "T1": t1_time,
                "T2": t2_time,
                "T3": t3_time
            }

            # Update any UI elements in parent if they exist
            if hasattr(self.parent, 'shift1_entry'):
                self.parent.shift1_entry.delete(0, "end")
                self.parent.shift1_entry.insert(0, str(t1_time))

            if hasattr(self.parent, 'shift2_entry'):
                self.parent.shift2_entry.delete(0, "end")
                self.parent.shift2_entry.insert(0, str(t2_time))

            if hasattr(self.parent, 'shift3_entry'):
                self.parent.shift3_entry.delete(0, "end")
                self.parent.shift3_entry.insert(0, str(t3_time))

            # Save to cache file
            self.save_settings()

            messagebox.showinfo("Success", "Shift times updated successfully")

        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers for shift times")

    def toggle_resolutions(self):
        self.expanded["resolution"] = not self.expanded["resolution"]
        self.create_settings()

    def create_resolutions_content(self):
        # Content frame
        content_frame = CTkFrame(self.content_frame, fg_color=("#333333", "#262626"))
        content_frame.pack(fill="x")

        # Shift time entries
        res_frame = CTkFrame(content_frame, fg_color="transparent")
        res_frame.pack(fill="x", pady=8, padx=8)

        # Dropdown for resolutions
        self.resolutions = [f"{w}x{h}" for w, h in FOUR_THREE_RESOLUTIONS]
        self.selected_res = StringVar(value=self.parent.selected_res)
        self.res_dropdown = CTkOptionMenu(res_frame, values=self.resolutions, variable=self.selected_res)
        self.res_dropdown.pack(pady=10)

        # Buttons
        btn_frame = CTkFrame(res_frame, fg_color="transparent")
        btn_frame.pack(fill="x", pady=8, padx=8)
        self.apply_button = CTkButton(btn_frame, text="Aplicar", command=self.apply_resolution)
        self.apply_button.pack(pady=10)

    def apply_resolution(self):
        self.parent.selected_res = self.selected_res.get()
        self.parent.geometry(self.parent.selected_res)
        self.save_settings()

    def save_settings(self):
        try:
            # Create cache directory if it doesn't exist
            if not os.path.exists("cache"):
                os.makedirs("cache")

            # Initialize the cache data
            cache = {}

            # Try to load existing cache if it exists
            cache_path = "cache/cache.json"
            if os.path.exists(cache_path):
                try:
                    with open(cache_path, "r") as f:
                        cache = json.load(f)
                except json.JSONDecodeError:
                    # Handle case where file exists but isn't valid JSON
                    cache = {}

            # Update shift times in cache
            cache["shift_times"] = self.parent.shift_times
            cache["selected_resolution"] = self.parent.selected_res

            # Write updated cache to file
            with open(cache_path, "w") as f:
                json.dump(cache, f, indent=4)

        except Exception as e:
            print(f"Error saving settings: {e}")
