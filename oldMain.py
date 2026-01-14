# Standard library imports
import itertools
import json
import os
import threading
import time

# Third-party imports
from customtkinter import *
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
from logic import *


set_appearance_mode("System")
set_default_color_theme("blue")
set_widget_scaling(1.0)

T1 = 6.7
T2 = 7.75
T3 = 7.75
T4 = 22.2
T5 = 22.2
SPINNER_INTERVAL_MS = 150
FOUR_THREE_RESOLUTIONS = [
    (640, 480),
    (800, 600),
    (1024, 768),
    (1280, 960),
    (1440, 1080),
    (1600, 1200),
    (1920, 1440),
]


class ProductionPlanner(CTk):
    def __init__(self):
        super().__init__()
        self.title("Production Planner")
        self.geometry("1280x960")
        self.resizable(False, False)

        self.input_fg_color = ("#B9B9BA", "#343638")

        self.max_ops = 5  # default

        # Initialize settings
        self.shift_times = {"T1": T1, "T2": T2, "T3": T3}  # default doesn't shift times in hours

        # Data for an import process
        self.import_data = {
            "plans_data": {},  # Raw-imported plans
            "organized_plans": {},  # Organized structure
            "selection_state": {  # Track selection status
                "month_years": {},
                "gamas": {},
                "linhas": {},
                "plans": {}
            },
            "expanded_states": {  # Track expanded nodes
                "month_years": {},
                "gamas": {},
                "linhas": {}
            }
        }

        self.settings_window = None  # Reference to settings window if open
        self.import_window = None  # Reference to import window if open
        self.loading_window = None  # Reference to loading window if open
        self.selected_line_data = None  # Reference to selected line data for simulation
        self.tooltip_window = None  # Reference to tooltip window if open

        # Create the main window
        self.create_widgets()

        # Load settings on startup
        self.create_settings_icon()
        self.create_saved_plans_view()

    ## GUI ####################################
    def create_widgets(self):
        # Create a top separator bar
        top_separator = CTkFrame(self, height=100, fg_color=("gray90", "gray15"))
        top_separator.pack(fill="x", pady=(0, 5))

        # Add keenfinity icon to the left side
        try:
            self.keenfinity_icon = CTkImage(
                light_image=Image.open("assets/icons/keenfinity.png"),
                dark_image=Image.open("assets/icons/keenfinity.png"),
                size=(400, 50)
            )
            keenfinity_label = CTkLabel(
                top_separator,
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
                top_separator,
                text="Planificador Automático de STP",
                font=CTkFont(size=22, weight="bold")
            )

            # This will center the title in the remaining space after the icon + separation
            def adjust_title_position(event):
                total_width = top_separator.winfo_width()
                icon_space = icon_width + separation
                remaining_width = total_width - icon_space
                center_of_remaining = icon_space + (remaining_width / 2)
                relative_position = center_of_remaining / total_width
                title_label.place(relx=relative_position, rely=0.5, anchor="center")

            # Bind to configure event so it adjusts when window resizes
            top_separator.bind("<Configure>", adjust_title_position)

            # Initial placement
            title_label.place(relx=0.6, rely=0.5, anchor="center")  # Initial estimate
        except Exception as e:
            # Fallback to centered title if icon fails to load
            title_label = CTkLabel(
                top_separator,
                text="Planificador Automático de STP",
                font=CTkFont(size=22, weight="bold")
            )
            title_label.place(relx=0.5, rely=0.5, anchor="center")

        # Create a container frame to hold all three frames
        container_frame = CTkFrame(self)
        container_frame.pack(padx=10, pady=10, fill="both", expand=True)
        container_frame.grid_columnconfigure(0, weight=1)
        container_frame.grid_columnconfigure(1, weight=6)
        container_frame.grid_columnconfigure(2, weight=6)
        container_frame.grid_columnconfigure(3, weight=1)
        container_frame.grid_rowconfigure(0, weight=1)

        # Create inputs frame on the left side
        self.inputs_frame = CTkFrame(container_frame)
        self.inputs_frame.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.inputs_frame.grid_columnconfigure(0, weight=1)
        self.inputs_frame.grid_columnconfigure(1, weight=1)

        # Create saved plans frame on the right
        self.saved_plans_frame = CTkFrame(container_frame)
        self.saved_plans_frame.grid(row=0, column=1, columnspan=2, padx=5, pady=5, sticky="nsew")
        self.saved_plans_frame.grid_columnconfigure(0, weight=1)
        self.saved_plans_frame.grid_columnconfigure(1, weight=1)

        # Create simulation frame in the middle
        self.simulation_frame = CTkFrame(container_frame)
        self.simulation_frame.grid(row=0, column=3, padx=5, pady=5, sticky="nsew")
        self.simulation_frame.grid_columnconfigure(0, weight=1)
        self.simulation_frame.grid_columnconfigure(1, weight=1)

        # Plan Inputs Section
        plan_section_label = CTkLabel(self.inputs_frame, text="🔍 Configurações do Plano", font=CTkFont(weight="bold"))
        plan_section_label.grid(row=0, column=0, columnspan=2, pady=(10, 5), padx=20, sticky="w")

        # Create a frame for month/year selection
        date_frame = CTkFrame(self.inputs_frame, fg_color="transparent")
        date_frame.grid(row=1, column=0, columnspan=2, pady=5, padx=20, sticky="ew")

        # Month selection
        months = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
                  "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        CTkLabel(date_frame, text="📅 Mês:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.month_option = CTkOptionMenu(date_frame, values=months, width=100)

        # Set default to current month
        from datetime import datetime
        current_month = datetime.now().month
        self.month_option.set(months[current_month - 1])
        self.month_option.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        # Year selection
        current_year = datetime.now().year
        years = [str(year) for year in range(current_year, current_year + 10)]
        CTkLabel(date_frame, text="📅  Ano:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
        self.year_option = CTkOptionMenu(date_frame, values=years, width=100)
        self.year_option.set(str(current_year))
        self.year_option.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        # Static Inputs
        self.quantity_entry = self._add_labeled_entry("📦 Meta de produção mensal:", 2, self.inputs_frame, padx=20,
                                                      placeholder="10000")
        self.part_type_entry = self._add_labeled_entry("📦 Gama de peça:", 3, self.inputs_frame, padx=20,
                                                       placeholder="Fire")
        self.production_line_entry = self._add_labeled_entry("🏭 Linha de produção:", 4, self.inputs_frame, padx=20,
                                                             placeholder="LXX")
        self.part_number_entry = self._add_labeled_entry("🏷 Part Number:", 5, self.inputs_frame, padx=20,
                                                         placeholder="XXX.XXX.XXX")

        # Max operadores dropdown
        CTkLabel(self.inputs_frame, text="👥 Máx. operadores por turno:").grid(row=6, column=0, pady=5, padx=20)
        self.max_ops_option = CTkOptionMenu(self.inputs_frame, values=[str(i) for i in range(1, 11)],
                                            command=self.generate_yield_inputs)
        self.max_ops_option.set("2")
        self.max_ops_option.grid(row=6, column=1, pady=5, padx=20)

        # Save Plan button
        self.save_button = CTkButton(self.inputs_frame, text="📥 Guardar Plano",
                                     command=self.save_plan)
        self.save_button.grid(row=7, column=0, columnspan=2, pady=10, padx=20, sticky="ew")

        # Separator for better layout
        CTkLabel(self.inputs_frame, text="", height=10).grid(row=8, column=0, columnspan=2)

        # Run Section
        run_section_label = CTkLabel(self.simulation_frame, text="🛠 Configurações de Simulação",
                                     font=CTkFont(weight="bold"))
        run_section_label.grid(row=0, column=0, columnspan=2, pady=(10, 5), padx=20, sticky="w")

        # Plan mode dropdown
        CTkLabel(self.simulation_frame, text="📋 Modo do plano de produção:").grid(row=1, column=0, pady=5, padx=20,
                                                                                  sticky="w")
        self.plan_mode_option = CTkOptionMenu(self.simulation_frame, values=["Fastest Possible", "N Day Schedule"],
                                              command=self.update_plan_mode)
        self.plan_mode_option.set("N Day Schedule")
        self.plan_mode_option.grid(row=1, column=1, pady=5, padx=20, sticky="ew")

        # Number of days entry
        self.number_of_days_entry = self._add_labeled_entry("📅 Número de dias no mês:", 2, self.simulation_frame,
                                                            padx=20)

        self.downtime_entry = self._add_labeled_entry("⚠️ Tempo de paragem (h):", 3, self.simulation_frame, padx=20,
                                                      placeholder="0")

        # Selected Line Frame
        self.selected_line_frame = CTkFrame(self.simulation_frame)
        self.simulation_frame.rowconfigure(4, weight=1)  # Permite que esta linha expanda verticalmente
        self.selected_line_frame.grid(row=4, column=0, columnspan=2, pady=5, padx=20,
                                      sticky="nsew")  # 'nsew' em vez de 'ew'
        self.line_placeholder = CTkLabel(self.selected_line_frame,
                                         text="Escolha uma linha para simular",
                                         fg_color=("#E5E5E5", "#333333"),
                                         corner_radius=6)
        self.line_placeholder.pack(fill="both", expand=True, padx=10, pady=10)

        # Calculate Plan button directly under plan settings
        self.calculate_button = CTkButton(self.simulation_frame, text="🧮 Calcular Plano",
                                          command=self.run_simulation)
        self.simulation_frame.rowconfigure(5, weight=0)  # Esta linha não deve expandir
        self.calculate_button.grid(row=5, column=0, columnspan=2, pady=10, padx=20, sticky="ew")

        # Add separator for better layout
        self.simulation_frame.rowconfigure(6, weight=0)  # Esta linha não deve expandir
        CTkLabel(self.simulation_frame, text="", height=10).grid(row=6, column=0, columnspan=2)

        # Saved plans section title
        saved_plans_label = CTkLabel(self.saved_plans_frame, text="💾 Planos Guardados", font=CTkFont(weight="bold"))
        saved_plans_label.grid(row=0, column=0, columnspan=2, pady=(10, 5), padx=20, sticky="w")

        self.result_box = CTkTextbox(self, width=1100, height=250)
        self.result_box.pack(pady=10)

        self.yield_inputs = {}
        self.plan_mode = "ndays"

        self.generate_yield_inputs(self.max_ops_option.get())

    def run_simulation(self):
        if self.plan_mode == "fastest":
            calculate_fastest_plan(self)
        elif self.plan_mode == "ndays":
            calculate_Nday_plan(self)
        return

    def _add_labeled_entry(self, label_text, row, container, padx=10, placeholder=""):
        CTkLabel(container, text=label_text).grid(row=row, column=0, padx=padx, pady=5, sticky="e")
        entry = CTkEntry(container, fg_color=self.input_fg_color, placeholder_text=placeholder)
        entry.grid(row=row, column=1, padx=padx, pady=5)
        return entry

    def update_plan_mode(self, value):
        if value == "Fastest Possible":
            self.plan_mode = "fastest"
        elif value == "N Day Schedule":
            self.plan_mode = "ndays"

    def generate_yield_inputs(self, value):
        # Store the max operators value
        self.max_ops = int(value)

        # Remove any existing yield inputs frame if it exists
        for widget in self.inputs_frame.winfo_children():
            if hasattr(widget, 'yield_frame_tag') and widget.yield_frame_tag:
                widget.destroy()

        # Configure inputs_frame to make row 8 expandable
        self.inputs_frame.grid_rowconfigure(8, weight=1)

        yield_frame = CTkFrame(self.inputs_frame)
        yield_frame.yield_frame_tag = True  # Tag to identify this frame later
        yield_frame.grid(row=8, column=0, columnspan=2, sticky="nsew", padx=20, pady=(5, 5))

        # Add the title for yield inputs section
        CTkLabel(yield_frame, text="🎯 Capacidade por número de operadores",
                 font=CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=(5, 10))

        # Create a grid frame for the input fields that expands to fill space
        grid_frame = CTkFrame(yield_frame, fg_color="transparent")
        grid_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Create the yield input fields in the grid
        self.common_yield_inputs = []
        for i in range(1, self.max_ops + 1):
            row = (i - 1) // 2
            col_offset = 0 if i % 2 == 1 else 2

            CTkLabel(grid_frame, text=f"{i} ops:").grid(
                row=row, column=0 + col_offset, padx=5, pady=2, sticky="e")
            e = CTkEntry(grid_frame, width=90, placeholder_text="capacidade", fg_color=self.input_fg_color)
            e.grid(row=row, column=1 + col_offset, padx=5, pady=2)
            self.common_yield_inputs.append(e)

        # This will push the save button down to appear after the yield inputs
        # Configure row 9 to not expand
        self.inputs_frame.grid_rowconfigure(9, weight=0)
        self.save_button.grid(row=9, column=0, columnspan=2, pady=10, padx=20, sticky="ew")

    def create_settings_icon(self):
        # Create a frame for the settings icon in the top right corner
        settings_frame = CTkFrame(self, fg_color="transparent")
        settings_frame.place(relx=1.0, rely=0, anchor="ne", x=-10, y=10)

        # Load and display the settings icon
        try:
            self.settings_icon_img = CTkImage(
                light_image=Image.open("assets/icons/settings.png"),
                dark_image=Image.open("assets/icons/settings.png"),
                size=(24, 24)
            )
            self.settings_btn = CTkButton(
                settings_frame,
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
        self.settings_window = SettingsWindow(self)

    def save_plan(self):
        # Check if all required fields are filled
        required_fields = {
            "Meta de produção mensal": self.quantity_entry.get(),
            "Gama de peça": self.part_type_entry.get(),
            "Linha de produção": self.production_line_entry.get(),
            "Part Number": self.part_number_entry.get()
        }

        # Verify all fields are filled
        missing_fields = [field for field, value in required_fields.items() if not value]
        if missing_fields:
            messagebox.showerror("Erro", f"Por favor preencha os seguintes campos: {', '.join(missing_fields)}")
            return

        # Get yield inputs
        yields = {}
        for i, entry in enumerate(self.common_yield_inputs):
            try:
                if entry.get():
                    yields[str(i + 1)] = float(entry.get())
                else:
                    messagebox.showerror("Erro", f"Por favor preencha a capacidade para {i + 1} operador(es)")
                    return
            except ValueError:
                messagebox.showerror("Erro", f"Valor inválido para {i + 1} operador(es)")
                return

        # Create the data structure without tempos_turno
        plan_data = {
            "month": self.month_option.get(),
            "year": self.year_option.get(),
            "meta_producao": float(self.quantity_entry.get()),
            "gama_peca": self.part_type_entry.get(),
            "linha_producao": self.production_line_entry.get(),
            "part_number": self.part_number_entry.get(),
            "max_operadores": int(self.max_ops_option.get()),
            "capacidades": yields
        }

        # Create plans directory if it doesn't exist
        if not os.path.exists("plans"):
            os.makedirs("plans")

        # Generate filename
        filename = f"{self.year_option.get()}_{self.month_option.get()}_{self.production_line_entry.get()}_{self.part_type_entry.get()}_{self.part_number_entry.get()}.json"
        # Replace any characters that might be invalid in filenames
        filename = filename.replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_")
        filename = filename.replace("?", "_").replace("\"", "_").replace("<", "_").replace(">", "_").replace("|", "_")
        filepath = os.path.join("plans", filename)

        try:
            # Write the data to the file
            with open(filepath, "w") as f:
                json.dump(plan_data, f, indent=4)
            messagebox.showinfo("Sucesso", f"Plano guardado com sucesso: {filename}")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao guardar o plano: {str(e)}")

        try:
            # Write the data to the file
            with open(filepath, "w") as f:
                json.dump(plan_data, f, indent=4)
            messagebox.showinfo("Sucesso", f"Plano guardado com sucesso: {filename}")

            # Refresh the saved plans view
            self.create_saved_plans_view()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao guardar o plano: {str(e)}")

    def load_saved_plans(self):
        """Load and organize all saved plans by Month/Year → Linha → Gama → Part Number"""
        plans_hierarchy = {}

        # Create plans directory if it doesn't exist
        if not os.path.exists("plans"):
            os.makedirs("plans")
            return plans_hierarchy

        # Read all json files from plans directory
        for file in os.listdir("plans"):
            if file.endswith(".json"):
                try:
                    file_path = os.path.join("plans", file)
                    with open(file_path, "r") as f:
                        plan_data = json.load(f)

                    month = plan_data.get("month", "Unknown")
                    year = plan_data.get("year", "Unknown")
                    month_year = f"{month} {year}"
                    gama = plan_data.get("gama_peca", "Unknown")
                    linha = plan_data.get("linha_producao", "Unknown")
                    part_number = plan_data.get("part_number", "Unknown")

                    # Create the nested structure - Linha primeiro, depois Gama
                    if month_year not in plans_hierarchy:
                        plans_hierarchy[month_year] = {}

                    if linha not in plans_hierarchy[month_year]:
                        plans_hierarchy[month_year][linha] = {}

                    if gama not in plans_hierarchy[month_year][linha]:
                        plans_hierarchy[month_year][linha][gama] = {}

                    # Store the full plan data for tooltip display
                    plans_hierarchy[month_year][linha][gama][part_number] = plan_data
                except Exception as e:
                    print(f"Error loading plan {file}: {e}")

        return plans_hierarchy

    def load_plan(self, plan_data):
        # Set month and year
        if "month" in plan_data:
            self.month_option.set(plan_data["month"])
        if "year" in plan_data:
            self.year_option.set(plan_data["year"])

        # Set input values from the saved plan
        self.quantity_entry.delete(0, "end")
        self.quantity_entry.insert(0, str(plan_data.get('meta_producao', '')))

        self.part_type_entry.delete(0, "end")
        self.part_type_entry.insert(0, plan_data.get('gama_peca', ''))

        self.production_line_entry.delete(0, "end")
        self.production_line_entry.insert(0, plan_data.get('linha_producao', ''))

        self.part_number_entry.delete(0, "end")
        self.part_number_entry.insert(0, plan_data.get('part_number', ''))

        # Set max operators
        self.max_ops_option.set(str(plan_data.get('max_operadores', 2)))

        # Set capacity values
        self.generate_yield_inputs(str(plan_data.get('max_operadores', 2)))

        # After the yield inputs are generated, populate them
        capacities = plan_data.get('capacidades', {})
        for i, entry in enumerate(self.common_yield_inputs):
            ops_num = str(i + 1)
            if ops_num in capacities:
                entry.delete(0, "end")
                entry.insert(0, str(capacities[ops_num]))

        messagebox.showinfo("Plano Carregado", "Plano carregado com sucesso!")

    def import_plans_from_excel(self):

        # Ask user to select an Excel file
        file_path = filedialog.askopenfilename(
            title="Selecionar arquivo Excel",
            filetypes=[("Excel files", "*.xlsx *.xls")]
        )

        if not file_path:
            return  # User canceled selection

        self.loading_window = LoadingWindow(self,
                                            message="A importar os dados do ficheiro excel. Pode demorar varios segundos para conjuntos grandes de dados.")

        # Force the window to appear and update
        self.loading_window.update()

        try:

            # Clear previous import data
            self.import_data = {
                "plans_data": {},
                "organized_plans": {},
                "selection_state": {
                    "month_years": {},
                    "gamas": {},
                    "linhas": {},
                    "plans": {}
                },
                "expanded_states": {
                    "month_years": {},
                    "gamas": {},
                    "linhas": {}
                }
            }

            # Read Excel file
            excel_file = pd.ExcelFile(file_path)

            # Check if required sheets exist
            required_sheets = ["Quantities", "Capacities"]
            missing_sheets = [sheet for sheet in required_sheets if sheet not in excel_file.sheet_names]

            if missing_sheets:
                messagebox.showerror("Erro",
                                     f"O arquivo Excel não contém as folhas necessárias: {', '.join(missing_sheets)}")
                return

            # First, read sheets without headers to find where the actual headers are
            capacities_raw = excel_file.parse("Capacities", header=None)
            quantities_raw = excel_file.parse("Quantities", header=None)

            # Find the row containing "10NC" in each sheet
            cap_header_row = -1
            for i, row in capacities_raw.iterrows():
                if "10NC" in row.values:
                    cap_header_row = i
                    break

            quant_header_row = -1
            for i, row in quantities_raw.iterrows():
                if "10NC" in row.values:
                    quant_header_row = i
                    break

            if cap_header_row == -1 or quant_header_row == -1:
                messagebox.showerror("Erro", "Não foi possível encontrar o cabeçalho '10NC' nas planilhas.")
                return

            # Now re-read with the proper header rows
            capacities_df = excel_file.parse("Capacities", header=cap_header_row)
            quantities_df = excel_file.parse("Quantities", header=quant_header_row)

            # Clean up column names - pandas might add .1, .2 for duplicate columns
            capacities_df.columns = [str(col).split('.')[0] for col in capacities_df.columns]
            quantities_df.columns = [str(col).split('.')[0] for col in quantities_df.columns]

            # Replace NaN column names with empty strings
            capacities_df.columns = [col if not pd.isna(col) else "" for col in capacities_df.columns]
            quantities_df.columns = [col if not pd.isna(col) else "" for col in quantities_df.columns]

            # Process capacities data
            capacities_data = self.process_capacities(capacities_df)

            # Process quantities data and combine with capacities
            self.import_data["plans_data"] = self.process_quantities(quantities_df, capacities_data)

            if self.import_data["plans_data"]:
                self.show_import_selection_dialog(self.import_data["plans_data"])

                # Closes the loading window
                self.loading_window.close()
                self.loading_window = None
            else:
                messagebox.showinfo("Importação concluída", "Nenhum plano válido encontrado para importação.")


        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao importar arquivo: {str(e)}")
            import traceback
            traceback.print_exc()  # Print detailed error for debugging

    def process_capacities(self, df):
        """Process the Capacities sheet from the Excel file"""
        capacities_data = {}

        # Check if required columns exist
        required_columns = ["10NC", "Internal Family", "Prod Line"]
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            messagebox.showerror("Erro",
                                 f"A folha 'Capacities' não contém as colunas necessárias: {', '.join(missing_columns)}")
            return capacities_data

        # Get column indices instead of names to avoid duplicate column issues
        required_indices = {}
        for col in required_columns:
            if col in df.columns:
                required_indices[col] = df.columns.get_loc(col)
                # If get_loc returns a mask or a list, take the first occurrence
                if not isinstance(required_indices[col], int):
                    required_indices[col] = df.columns.get_indexer([col])[0]

        # Find numeric columns (1-10) by position
        operator_columns = {}
        for i, col in enumerate(df.columns):
            try:
                # Convert column name to int if possible
                col_int = int(str(col))
                if 1 <= col_int <= 10 and col_int not in operator_columns:
                    # Store column index, not name
                    operator_columns[col_int] = i
            except (ValueError, TypeError):
                continue

        # Iterate through rows
        for idx, row in df.iterrows():

            # Update loading window counter
            self.loading_window.update_counter(f"A processar as capacidades {idx} de {len(df)}...")

            # Access by position to avoid duplicate column issues
            part_number = str(row.iloc[required_indices["10NC"]]).strip()
            gama = str(row.iloc[required_indices["Internal Family"]]).strip()
            linha = str(row.iloc[required_indices["Prod Line"]]).strip()

            # Skip row if any key field is empty
            if not part_number or not gama or not linha or pd.isna(part_number) or pd.isna(gama) or pd.isna(linha):
                continue

            # Find operator capacities
            operator_capacities = {}
            max_operators = 0

            # Use column indices to access values
            for op_num, col_idx in operator_columns.items():

                try:
                    # Use iloc to access by position instead of by label
                    value = row.iloc[col_idx]
                    if not pd.isna(value):
                        capacity = float(value)
                        if capacity > 0:
                            operator_capacities[str(op_num)] = capacity
                            max_operators = max(max_operators, op_num)
                except (ValueError, TypeError, IndexError) as e:
                    print(f"Error processing operator column {op_num} in {col_idx}: {e}")
                    continue

            # Only store if we found at least one valid capacity
            if operator_capacities:
                operator_capacities = {op: round(capacity) for op, capacity in operator_capacities.items()}
                key = f"{part_number}|{gama}|{linha}"
                capacities_data[key] = {
                    "max_operators": max_operators,
                    "capacities": operator_capacities
                }

        return capacities_data

    def process_quantities(self, df, capacities_data):
        """Process the Quantities sheet from the Excel file"""
        plans_data = {}

        # Check if required columns exist
        required_columns = ["10NC", "Internal Family", "Prod Line"]
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            messagebox.showerror("Erro",
                                 f"A folha 'Quantities' não contém as colunas necessárias: {', '.join(missing_columns)}")
            return plans_data

        # Get column indices instead of names to avoid duplicate column issues
        required_indices = {}
        for col in required_columns:
            if col in df.columns:
                required_indices[col] = df.columns.get_loc(col)
                # If get_loc returns a mask or a list, take the first occurrence
                if not isinstance(required_indices[col], int):
                    required_indices[col] = df.columns.get_indexer([col])[0]

        # Map of month numbers to full names
        month_num_map = {
            "1": "Janeiro", "2": "Fevereiro", "3": "Março",
            "4": "Abril", "5": "Maio", "6": "Junho",
            "7": "Julho", "8": "Agosto", "9": "Setembro",
            "01": "Janeiro", "02": "Fevereiro", "03": "Março",
            "04": "Abril", "05": "Maio", "06": "Junho",
            "07": "Julho", "08": "Agosto", "09": "Setembro",
            "10": "Outubro", "11": "Novembro", "12": "Dezembro"
        }

        # Identify month/year columns
        month_year_cols = []

        for col in df.columns:
            # Skip required columns
            if col in required_columns:
                continue

            # Handle datetime objects (appear as '2025-01-01 00:00:00')
            if isinstance(col, pd.Timestamp):
                month_num = str(col.month)
                year = str(col.year)

                if month_num in month_num_map:
                    month_name = month_num_map[month_num]
                    month_year_cols.append((col, month_name, year))

            # Handle string that looks like datetime
            elif isinstance(col, str):
                # Try to parse as datetime string
                if '-' in col and col.count('-') >= 2:
                    try:
                        dt_obj = pd.to_datetime(col)
                        month_num = str(dt_obj.month)
                        year = str(dt_obj.year)

                        if month_num in month_num_map:
                            month_name = month_num_map[month_num]
                            month_year_cols.append((col, month_name, year))
                    except:
                        pass

                # Format: jan/25, fev/25, etc.
                elif '/' in col and len(col.split('/')) == 2:
                    month_abbr, year_part = col.lower().split('/')
                    # Month abbreviation map
                    month_map = {
                        "jan": "Janeiro", "fev": "Fevereiro", "mar": "Março",
                        "abr": "Abril", "mai": "Maio", "jun": "Junho",
                        "jul": "Julho", "ago": "Agosto", "set": "Setembro",
                        "out": "Outubro", "nov": "Novembro", "dez": "Dezembro",
                        # English versions
                        "feb": "Fevereiro", "apr": "Abril", "may": "Maio",
                        "aug": "Agosto", "sep": "Setembro", "oct": "Outubro",
                        "dec": "Dezembro"
                    }
                    if month_abbr in month_map and year_part.isdigit():
                        month_name = month_map[month_abbr]
                        year = "20" + year_part if len(year_part) == 2 else year_part
                        month_year_cols.append((col, month_name, year))

        # Process each row
        for idx, row in df.iterrows():

            # Update loading window
            self.loading_window.update_counter(f"A processar as quantidades {idx} de {len(df)}...")

            # Access by position to avoid duplicate column issues
            part_number = str(row.iloc[required_indices["10NC"]]).strip()
            gama = str(row.iloc[required_indices["Internal Family"]]).strip()
            linha = str(row.iloc[required_indices["Prod Line"]]).strip()

            # Skip row if any key field is empty
            if not part_number or not gama or not linha or pd.isna(part_number) or pd.isna(gama) or pd.isna(linha):
                continue

            # Look for capacities data
            key = f"{part_number}|{gama}|{linha}"
            if key not in capacities_data:
                continue

            capacity_info = capacities_data[key]

            # Process each month/year column
            for col_info in month_year_cols:

                col, month_name, year = col_info
                month_year = f"{month_name} {year}"

                try:
                    # Get quantity using direct column access
                    quantity = row[col]

                    # Skip if no quantity or quantity is 0
                    if pd.isna(quantity) or quantity <= 0:
                        continue

                    # Convert to integer
                    quantity = int(float(quantity))

                    # Create or update plan data
                    if month_year not in plans_data:
                        plans_data[month_year] = {}

                    plans_data[month_year][key] = {
                        "month": month_name,
                        "year": year,
                        "quantidade": quantity,
                        "gama": gama,
                        "linha": linha,
                        "part_number": part_number,
                        "max_operadores": capacity_info["max_operators"],
                        "capacidades": capacity_info["capacities"]
                    }

                except (ValueError, TypeError) as e:
                    print(f"Error processing quantity for {key}, column {col}: {e}")
                    continue

        return plans_data

    def toggle_import_selection(self, category, key):

        if category not in self.import_data["selection_state"]:
            return

        # Get the checkbox variable
        if f"{category[:-1]}_cb_{key}" not in self.import_data["widget_refs"]:
            return

        widget, var = self.import_data["widget_refs"][f"{category[:-1]}_cb_{key}"]
        is_selected = var.get()

        # Update selection state
        self.import_data["selection_state"][category][key] = is_selected

        if category == "month_years":
            month_year = key

            # Update all linhas under this month_year
            if month_year in self.import_data["organized_plans"]:
                for linha in self.import_data["organized_plans"][month_year]:
                    linha_key = f"{month_year}_{linha}"
                    if f"linha_cb_{linha_key}" in self.import_data["widget_refs"]:
                        _, linha_var = self.import_data["widget_refs"][f"linha_cb_{linha_key}"]
                        linha_var.set(is_selected)
                        self.import_data["selection_state"]["linhas"][linha_key] = is_selected

                        # Update all gamas under this linha
                        if linha in self.import_data["organized_plans"][month_year]:
                            for gama in self.import_data["organized_plans"][month_year][linha]:
                                gama_key = f"{month_year}_{linha}_{gama}"
                                if f"gama_cb_{gama_key}" in self.import_data["widget_refs"]:
                                    _, gama_var = self.import_data["widget_refs"][f"gama_cb_{gama_key}"]
                                    gama_var.set(is_selected)
                                    self.import_data["selection_state"]["gamas"][gama_key] = is_selected

                                    # Update all plans under this gama
                                    if gama in self.import_data["organized_plans"][month_year][linha]:
                                        for part_key in self.import_data["organized_plans"][month_year][linha][gama]:
                                            plan_fullkey = f"{month_year}_{part_key}"
                                            if f"plan_cb_{plan_fullkey}" in self.import_data["widget_refs"]:
                                                _, plan_var = self.import_data["widget_refs"][f"plan_cb_{plan_fullkey}"]
                                                plan_var.set(is_selected)
                                                self.import_data["selection_state"]["plans"][plan_fullkey] = is_selected

        elif category == "linhas":
            month_year, linha = key.split("_", 1)
            # Update all gamas under this linha
            if (month_year in self.import_data["organized_plans"] and
                    linha in self.import_data["organized_plans"][month_year]):
                for gama in self.import_data["organized_plans"][month_year][linha]:
                    gama_key = f"{month_year}_{linha}_{gama}"
                    if f"gama_cb_{gama_key}" in self.import_data["widget_refs"]:
                        _, gama_var = self.import_data["widget_refs"][f"gama_cb_{gama_key}"]
                        gama_var.set(is_selected)
                        self.import_data["selection_state"]["gamas"][gama_key] = is_selected

                        # Update all plans under this gama
                        if gama in self.import_data["organized_plans"][month_year][linha]:
                            for part_key in self.import_data["organized_plans"][month_year][linha][gama]:
                                plan_fullkey = f"{month_year}_{part_key}"
                                if f"plan_cb_{plan_fullkey}" in self.import_data["widget_refs"]:
                                    _, plan_var = self.import_data["widget_refs"][f"plan_cb_{plan_fullkey}"]
                                    plan_var.set(is_selected)
                                    self.import_data["selection_state"]["plans"][plan_fullkey] = is_selected

            # Update parent month_year checkbox based on all linhas
            self.update_parent_checkbox(month_year, "month_years")

        elif category == "gamas":
            month_year, linha, gama = key.split("_", 2)
            # Update all plans under this gama
            if (month_year in self.import_data["organized_plans"] and
                    linha in self.import_data["organized_plans"][month_year] and
                    gama in self.import_data["organized_plans"][month_year][linha]):
                for part_key in self.import_data["organized_plans"][month_year][linha][gama]:
                    plan_fullkey = f"{month_year}_{part_key}"
                    if f"plan_cb_{plan_fullkey}" in self.import_data["widget_refs"]:
                        _, plan_var = self.import_data["widget_refs"][f"plan_cb_{plan_fullkey}"]
                        plan_var.set(is_selected)
                        self.import_data["selection_state"]["plans"][plan_fullkey] = is_selected

            # Update parent linha checkbox based on all gamas
            linha_key = f"{month_year}_{linha}"
            self.update_parent_checkbox(linha_key, "linhas")

            # Update grandparent month_year checkbox
            self.update_parent_checkbox(month_year, "month_years")

        elif category == "plans":
            month_year, part_key = key.split("_", 1)
            part_number, gama, linha = part_key.split("|")

            # Update parent gama checkbox based on all plans
            gama_key = f"{month_year}_{linha}_{gama}"
            self.update_parent_checkbox(gama_key, "gamas")

            # Update grandparent linha checkbox
            linha_key = f"{month_year}_{linha}"
            self.update_parent_checkbox(linha_key, "linhas")

            # Update great-grandparent month_year checkbox
            self.update_parent_checkbox(month_year, "month_years")

    def update_parent_checkbox(self, parent_key, parent_category):
        """Update parent checkbox based on children states"""
        if parent_category == "month_years":
            # Check all linhas under this month_year
            month_year = parent_key
            all_selected = True
            any_selected = False

            for linha in self.import_data["organized_plans"][month_year]:
                linha_key = f"{month_year}_{linha}"
                linha_state = self.import_data["selection_state"]["linhas"].get(linha_key, False)
                if not linha_state:
                    all_selected = False
                if linha_state:
                    any_selected = True

            # Update month_year checkbox
            if f"month_year_cb_{month_year}" in self.import_data["widget_refs"]:
                _, month_var = self.import_data["widget_refs"][f"month_year_cb_{month_year}"]
                month_var.set(all_selected)
                self.import_data["selection_state"]["month_years"][month_year] = all_selected

        elif parent_category == "linhas":
            # Check all gamas under this linha
            linha_key = parent_key
            month_year, linha = linha_key.split("_", 1)
            all_selected = True
            any_selected = False

            for gama in self.import_data["organized_plans"][month_year][linha]:
                gama_key = f"{month_year}_{linha}_{gama}"
                gama_state = self.import_data["selection_state"]["gamas"].get(gama_key, False)
                if not gama_state:
                    all_selected = False
                if gama_state:
                    any_selected = True

            # Update linha checkbox
            if f"linha_cb_{linha_key}" in self.import_data["widget_refs"]:
                _, linha_var = self.import_data["widget_refs"][f"linha_cb_{linha_key}"]
                linha_var.set(all_selected)
                self.import_data["selection_state"]["linhas"][linha_key] = all_selected

        elif parent_category == "gamas":
            # Check all plans under this gama
            gama_key = parent_key
            month_year, linha, gama = gama_key.split("_", 2)
            all_selected = True
            any_selected = False

            for part_key in self.import_data["organized_plans"][month_year][linha][gama]:
                plan_fullkey = f"{month_year}_{part_key}"
                plan_state = self.import_data["selection_state"]["plans"].get(plan_fullkey, False)
                if not plan_state:
                    all_selected = False
                if plan_state:
                    any_selected = True

            # Update gama checkbox
            if f"gama_cb_{gama_key}" in self.import_data["widget_refs"]:
                _, gama_var = self.import_data["widget_refs"][f"gama_cb_{gama_key}"]
                gama_var.set(all_selected)
                self.import_data["selection_state"]["gamas"][gama_key] = all_selected

    def toggle_import_expansion(self, category, key):
        """Toggle expansion state of a node without rebuilding the tree"""
        if category not in self.import_data["expanded_states"]:
            return

        # Toggle expansion state
        self.import_data["expanded_states"][category][key] = not self.import_data["expanded_states"][category].get(key,
                                                                                                                   False)
        is_expanded = self.import_data["expanded_states"][category][key]

        # Update arrow and show/hide container based on category
        if category == "month_years":
            if f"arrow_{key}" in self.import_data["widget_refs"] and f"container_{key}" in self.import_data[
                "widget_refs"]:
                arrow = self.import_data["widget_refs"][f"arrow_{key}"]
                container = self.import_data["widget_refs"][f"container_{key}"]
                arrow.configure(text="▼" if is_expanded else "▶")

                if is_expanded:
                    container.pack(fill="x", padx=20)
                else:
                    container.pack_forget()

        elif category == "linhas":
            if f"arrow_linha_{key}" in self.import_data["widget_refs"] and f"container_linha_{key}" in self.import_data[
                "widget_refs"]:
                arrow = self.import_data["widget_refs"][f"arrow_linha_{key}"]
                container = self.import_data["widget_refs"][f"container_linha_{key}"]
                arrow.configure(text="▼" if is_expanded else "▶")

                if is_expanded:
                    container.pack(fill="x", padx=20)
                else:
                    container.pack_forget()

        elif category == "gamas":
            if f"arrow_gama_{key}" in self.import_data["widget_refs"] and f"container_gama_{key}" in self.import_data[
                "widget_refs"]:
                arrow = self.import_data["widget_refs"][f"arrow_gama_{key}"]
                container = self.import_data["widget_refs"][f"container_gama_{key}"]
                arrow.configure(text="▼" if is_expanded else "▶")

                if is_expanded:
                    container.pack(fill="x", padx=20)
                else:
                    container.pack_forget()

    def process_selected_imports(self, plans_data_to_import):

        # Create plans directory if it doesn't exist
        if not os.path.exists("plans"):
            os.makedirs("plans")

        # Initialize counters
        plans_saved = 0
        plans_failed = 0

        # Process each month/year
        for month_year, plans in plans_data_to_import.items():
            # Extract month and year
            month, year = month_year.rsplit(' ', 1)

            # Process each plan in this month/year
            for plan_key, plan_data in plans.items():

                try:
                    # Convert data to our internal format
                    formatted_plan = {
                        "month": plan_data["month"],
                        "year": plan_data["year"],
                        "quantity": plan_data["quantidade"],
                        "family": plan_data["gama"],
                        "line": plan_data["linha"],
                        "partnumber": plan_data["part_number"],
                        "operators": plan_data["max_operadores"],
                        "capacity": plan_data["capacidades"]
                    }

                    # Generate filename
                    filename = f"{year}_{month}_{plan_data['linha']}_{plan_data['gama']}_{plan_data['part_number']}.json"
                    # Replace any invalid filename characters
                    filename = filename.replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_")
                    filename = filename.replace("?", "_").replace("\"", "_").replace("<", "_").replace(">",
                                                                                                       "_").replace("|",
                                                                                                                    "_")
                    filepath = os.path.join("plans", filename)

                    self.loading_window.update_counter(f"A guardar plano {filename}")

                    # Write the data to the file
                    with open(filepath, "w") as f:
                        json.dump(formatted_plan, f, indent=4)

                    plans_saved += 1

                except Exception as e:
                    print(f"Error saving plan {plan_key}: {str(e)}")
                    plans_failed += 1

        # Show success message
        if plans_saved > 0:
            if plans_failed > 0:
                self.loading_window.close()
                self.loading_window = None
                messagebox.showinfo("Importação concluída",
                                    f"{plans_saved} planos foram importados com sucesso.\n{plans_failed} planos falharam durante a importação.")
            else:
                messagebox.showinfo("Importação concluída", f"{plans_saved} planos foram importados com sucesso.")
        else:
            messagebox.showinfo("Importação concluída", "Nenhum plano foi importado com sucesso.")

        # Refresh the saved plans view
        self.create_saved_plans_view()

    def toggle_month_year_expansion(self, month_year):
        """Toggle the expansion state of a month/year node"""
        self.saved_plans_data["expanded_states"]["month_years"][month_year] = not \
            self.saved_plans_data["expanded_states"]["month_years"].get(month_year, False)

        is_expanded = self.saved_plans_data["expanded_states"]["month_years"][month_year]

        # Atualizar o ícone da seta
        if f"arrow_{month_year}" in self.saved_plans_data["widget_refs"]:
            arrow = self.saved_plans_data["widget_refs"][f"arrow_{month_year}"]
            arrow.configure(text="▼" if is_expanded else "▶")

        # Mostrar/ocultar o contêiner de linhas
        if f"container_{month_year}" in self.saved_plans_data["widget_refs"]:
            container = self.saved_plans_data["widget_refs"][f"container_{month_year}"]
            if is_expanded:
                container.pack(fill="x", padx=20)
            else:
                container.pack_forget()

    def toggle_linha_expansion(self, month_year, linha):
        """Toggle the expansion state of a linha node"""
        linha_key = f"{month_year}_{linha}"
        self.saved_plans_data["expanded_states"]["linhas"][linha_key] = not \
            self.saved_plans_data["expanded_states"]["linhas"].get(linha_key, False)

        is_expanded = self.saved_plans_data["expanded_states"]["linhas"][linha_key]

        # Atualizar o ícone da seta
        if f"arrow_linha_{linha_key}" in self.saved_plans_data["widget_refs"]:
            arrow = self.saved_plans_data["widget_refs"][f"arrow_linha_{linha_key}"]
            arrow.configure(text="▼" if is_expanded else "▶")

        # Mostrar/ocultar o contêiner de gamas
        if f"container_linha_{linha_key}" in self.saved_plans_data["widget_refs"]:
            container = self.saved_plans_data["widget_refs"][f"container_linha_{linha_key}"]
            if is_expanded:
                container.pack(fill="x", padx=20)
            else:
                container.pack_forget()

    def toggle_gama_expansion(self, month_year, linha, gama):
        """Toggle the expansion state of a gama node"""
        gama_key = f"{month_year}_{linha}_{gama}"
        self.saved_plans_data["expanded_states"]["gamas"][gama_key] = not \
            self.saved_plans_data["expanded_states"]["gamas"].get(gama_key, False)

        is_expanded = self.saved_plans_data["expanded_states"]["gamas"][gama_key]

        # Atualizar o ícone da seta
        if f"arrow_gama_{gama_key}" in self.saved_plans_data["widget_refs"]:
            arrow = self.saved_plans_data["widget_refs"][f"arrow_gama_{gama_key}"]
            arrow.configure(text="▼" if is_expanded else "▶")

        # Mostrar/ocultar o contêiner de planos
        if f"container_gama_{gama_key}" in self.saved_plans_data["widget_refs"]:
            container = self.saved_plans_data["widget_refs"][f"container_gama_{gama_key}"]
            if is_expanded:
                container.pack(fill="x", padx=20)
            else:
                container.pack_forget()

    def create_saved_plans_view(self):
        """Create the saved plans view with proper variable separation"""
        # Clear existing widgets
        for widget in self.saved_plans_frame.winfo_children():
            widget.destroy()

        # Configure grid weights for proper expansion
        self.saved_plans_frame.grid_rowconfigure(1, weight=1)
        self.saved_plans_frame.grid_columnconfigure(0, weight=1)
        self.saved_plans_frame.grid_columnconfigure(1, weight=1)

        # Initialize saved plans data structure (separate from import data)
        if not hasattr(self, 'saved_plans_data'):
            self.saved_plans_data = {
                "expanded_states": {
                    "month_years": {},
                    "linhas": {},
                    "gamas": {}
                },
                "widget_refs": {}  # Armazenar referências aos widgets
            }
        else:
            # Garantir que widget_refs exista
            if "widget_refs" not in self.saved_plans_data:
                self.saved_plans_data["widget_refs"] = {}
            else:
                # Limpar referências antigas
                self.saved_plans_data["widget_refs"] = {}

        # Create header
        header_label = CTkLabel(self.saved_plans_frame, text="📁 Planos Guardados",
                                font=CTkFont(size=12, weight="bold"))
        header_label.grid(row=0, column=0, columnspan=2, pady=10, padx=20, sticky="ew")

        # Create scrollable frame for plans - this should expand to fill available space
        scrollable_frame = CTkScrollableFrame(self.saved_plans_frame)
        scrollable_frame.grid(row=1, column=0, columnspan=2, pady=10, padx=20, sticky="nsew")

        # Load icons for buttons
        try:
            self.delete_icon = CTkImage(
                light_image=Image.open("assets/icons/delete.png"),
                dark_image=Image.open("assets/icons/delete.png"),
                size=(16, 16)
            )
            self.check_icon = CTkImage(
                light_image=Image.open("assets/icons/check.png"),
                dark_image=Image.open("assets/icons/check.png"),
                size=(16, 16)
            )
            self.add_icon = CTkImage(
                light_image=Image.open("assets/icons/add.png"),
                dark_image=Image.open("assets/icons/add.png"),
                size=(16, 16)
            )
        except Exception as e:
            print(f"Erro ao carregar ícones: {str(e)}")
            self.delete_icon = None
            self.check_icon = None
            self.add_icon = None

        # Load and organize saved plans
        saved_plans_hierarchy = self.load_saved_plans()

        if not saved_plans_hierarchy:
            no_plans_label = CTkLabel(scrollable_frame, text="Nenhum plano guardado encontrado.")
            no_plans_label.pack(pady=20)
        else:
            # Sort month/years chronologically
            def sort_key(month_year):
                month, year = month_year.rsplit(' ', 1)
                months_order = {
                    "Janeiro": "01", "Fevereiro": "02", "Março": "03", "Abril": "04",
                    "Maio": "05", "Junho": "06", "Julho": "07", "Agosto": "08",
                    "Setembro": "09", "Outubro": "10", "Novembro": "11", "Dezembro": "12"
                }
                return f"{year}-{months_order.get(month, '13')}"

            for month_year in sorted(saved_plans_hierarchy.keys(), key=sort_key, reverse=True):
                # Create month/year frame with different color
                month_frame = CTkFrame(scrollable_frame, fg_color=("#E8E8E8", "#2A2A2A"), corner_radius=8)
                month_frame.pack(fill="x", pady=5, padx=5)

                # Month/Year header
                month_header = CTkFrame(month_frame, fg_color="black")
                month_header.pack(fill="x", padx=5, pady=2)

                # Arrow for expansion
                is_month_expanded = self.saved_plans_data["expanded_states"]["month_years"].get(month_year, False)
                month_arrow = "▼" if is_month_expanded else "▶"
                month_arrow_label = CTkLabel(month_header, text=month_arrow, width=20)
                month_arrow_label.pack(side="left", padx=5)
                # Armazenar referência à seta
                self.saved_plans_data["widget_refs"][f"arrow_{month_year}"] = month_arrow_label

                # Month/Year label
                linha_count = len(saved_plans_hierarchy[month_year].values())
                month_label = CTkLabel(month_header, text=f"📅 {month_year} ({linha_count} linhas)",
                                       font=CTkFont(weight="bold", size=12), anchor="w")
                month_label.pack(side="left", fill="x", expand=True, pady=5)

                # Delete button for month/year
                month_delete_btn = CTkButton(month_header, image=self.delete_icon, text="", width=24, height=24,
                                             fg_color="transparent", hover_color=("#CCCCCC", "#333333"),
                                             command=lambda my=month_year: self.delete_month_year_plans(my))
                month_delete_btn.pack(side="right", padx=5)

                # Bind click events
                for widget in [month_arrow_label, month_label]:
                    widget.bind("<Button-1>", lambda e, my=month_year: self.toggle_month_year_expansion(my))

                # Linha container (only shown if month is expanded)
                linha_container = CTkFrame(month_frame, fg_color="transparent")

                self.saved_plans_data["widget_refs"][f"container_{month_year}"] = linha_container

                if is_month_expanded:
                    linha_container.pack(fill="x", padx=20)
                else:
                    linha_container.pack_forget()

                # Sort linhas
                linhas = sorted(saved_plans_hierarchy[month_year].keys())
                for linha in linhas:
                    # Create linha frame
                    linha_frame = CTkFrame(linha_container, fg_color=("#F0F0F0", "#252525"), corner_radius=6)
                    linha_frame.pack(fill="x", pady=3)

                    # Linha header
                    linha_header = CTkFrame(linha_frame, fg_color="transparent")
                    linha_header.pack(fill="x", padx=5, pady=2)

                    # Arrow for linha expansion
                    linha_key = f"{month_year}_{linha}"
                    is_linha_expanded = self.saved_plans_data["expanded_states"]["linhas"].get(linha_key, False)
                    linha_arrow = "▼" if is_linha_expanded else "▶"
                    linha_arrow_label = CTkLabel(linha_header, text=linha_arrow, width=20)
                    linha_arrow_label.pack(side="left", padx=5)
                    # Armazenar referência à seta da linha
                    self.saved_plans_data["widget_refs"][f"arrow_linha_{linha_key}"] = linha_arrow_label

                    # Linha label with count
                    gama_count = len(saved_plans_hierarchy[month_year][linha])
                    linha_label = CTkLabel(linha_header, text=f"🏭 {linha} ({gama_count} gamas)",
                                           font=CTkFont(size=11), anchor="w")
                    linha_label.pack(side="left", fill="x", expand=True, pady=3)

                    # Add button for linha
                    add_btn = CTkButton(linha_header, image=self.add_icon, text="", width=24, height=24,
                                        fg_color="transparent", hover_color=("#CCCCCC", "#333333"),
                                        command=lambda lk=linha_key: self.add_linha(lk))
                    add_btn.pack(side="right", padx=2)

                    # Delete button for linha
                    linha_delete_btn = CTkButton(linha_header, image=self.delete_icon, text="", width=24, height=24,
                                                 fg_color="transparent", hover_color=("#CCCCCC", "#333333"),
                                                 command=lambda my=month_year, l=linha: self.delete_linha_plans(my, l))
                    linha_delete_btn.pack(side="right", padx=2)

                    # Bind click events
                    for widget in [linha_arrow_label, linha_label]:
                        widget.bind("<Button-1>", lambda e, my=month_year, l=linha: self.toggle_linha_expansion(my, l))

                    # Gama container (only shown if linha is expanded)
                    gama_container = CTkFrame(linha_frame, fg_color="transparent")
                    # Armazenar referência ao contêiner de gamas
                    self.saved_plans_data["widget_refs"][f"container_linha_{linha_key}"] = gama_container

                    if is_linha_expanded:
                        gama_container.pack(fill="x", padx=20)
                    else:
                        gama_container.pack_forget()

                    # Sort gamas
                    gamas = sorted(saved_plans_hierarchy[month_year][linha].keys())
                    for gama in gamas:
                        # Create gama frame
                        gama_frame = CTkFrame(gama_container, fg_color=("#F8F8F8", "#1E1E1E"), corner_radius=6)
                        gama_frame.pack(fill="x", pady=2)

                        # Gama header
                        gama_header = CTkFrame(gama_frame, fg_color="transparent")
                        gama_header.pack(fill="x", padx=5, pady=2)

                        # Arrow for gama expansion
                        gama_key = f"{month_year}_{linha}_{gama}"
                        is_gama_expanded = self.saved_plans_data["expanded_states"]["gamas"].get(gama_key, False)
                        gama_arrow = "▼" if is_gama_expanded else "▶"
                        gama_arrow_label = CTkLabel(gama_header, text=gama_arrow, width=20)
                        gama_arrow_label.pack(side="left", padx=5)
                        # Armazenar referência à seta da gama
                        self.saved_plans_data["widget_refs"][f"arrow_gama_{gama_key}"] = gama_arrow_label

                        # Gama label
                        plan_count = len(saved_plans_hierarchy[month_year][linha][gama])
                        gama_label = CTkLabel(gama_header, text=f"📦 {gama} ({plan_count} planos)",
                                              font=CTkFont(size=10), anchor="w")
                        gama_label.pack(side="left", fill="x", expand=True, pady=3)

                        # Delete button for gama
                        gama_delete_btn = CTkButton(gama_header, image=self.delete_icon, text="", width=24, height=24,
                                                    fg_color="transparent", hover_color=("#CCCCCC", "#333333"),
                                                    command=lambda my=month_year, l=linha,
                                                                   g=gama: self.delete_gama_plans(my, l, g))
                        gama_delete_btn.pack(side="right", padx=5)

                        # Bind click events
                        for widget in [gama_arrow_label, gama_label]:
                            widget.bind("<Button-1>",
                                        lambda e, my=month_year, l=linha, g=gama: self.toggle_gama_expansion(my, l, g))

                        # Plans container (only shown if gama is expanded)
                        plans_container = CTkFrame(gama_frame, fg_color="transparent")
                        # Armazenar referência ao contêiner de planos
                        self.saved_plans_data["widget_refs"][f"container_gama_{gama_key}"] = plans_container

                        if is_gama_expanded:
                            plans_container.pack(fill="x", padx=20)
                        else:
                            plans_container.pack_forget()

                        # Display plans in this gama
                        for part_number in sorted(saved_plans_hierarchy[month_year][linha][gama]):
                            plan_data = saved_plans_hierarchy[month_year][linha][gama][part_number]
                            plan_frame = CTkFrame(plans_container, fg_color=("white", "#1A1A1A"), corner_radius=6)
                            plan_frame.pack(fill="x", pady=2)

                            plan_header = CTkFrame(plan_frame, fg_color="transparent")
                            plan_header.pack(fill="x", padx=5, pady=2)

                            # Formatted plan name display
                            plan_label = CTkLabel(plan_header, text=f"{part_number}",
                                                  font=CTkFont(size=9), anchor="w")
                            plan_label.pack(side="left", fill="x", expand=True, pady=3)

                            # Expand details button
                            plan_key = f"{month_year}_{linha}_{gama}_{part_number}"
                            tip_btn = CTkButton(plan_header, text="+",
                                                width=24, height=24, fg_color="gray",
                                                hover_color=("#CCCCCC", "#333333"))
                            tip_btn.pack(side="right", padx=2)
                            tip_btn.bind("<Button-1>", lambda e, pd=plan_data, pl=plan_label: self.toggle_plan_details(e, pd, pl))

                            # Load button (now with check icon)
                            load_btn = CTkButton(plan_header, image=self.check_icon, text="", width=24, height=24,
                                                 fg_color="transparent", hover_color=("#CCCCCC", "#333333"),
                                                 command=lambda pd=plan_data: self.load_plan(pd))
                            load_btn.pack(side="right", padx=2)

                            # Delete button
                            filename = f"{plan_data['year']}_{plan_data['month']}_{plan_data['linha_producao']}_{plan_data['gama_peca']}_{plan_data['part_number']}.json"
                            delete_btn = CTkButton(plan_header, image=self.delete_icon, text="", width=24, height=24,
                                                   fg_color="transparent", hover_color=("#CCCCCC", "#333333"),
                                                   command=lambda f=filename: self.delete_plan(f))
                            delete_btn.pack(side="right", padx=2)

            # Add buttons at the bottom - these should appear below the scrollable frame
            reload_button = CTkButton(self.saved_plans_frame, text="🔄 Recarregar Planos",
                                      command=self.create_saved_plans_view)
            reload_button.grid(row=2, column=0, columnspan=2, pady=(10, 5), padx=20, sticky="ew")

            import_excel_button = CTkButton(self.saved_plans_frame, text="📊 Importar Planos do Excel",
                                            command=self.import_plans_from_excel)
            import_excel_button.grid(row=3, column=0, columnspan=2, pady=(5, 10), padx=20, sticky="ew")

    def toggle_plan_details(self, event, plan_data, plan_label):

        # Gets the button
        tip_btn = event.widget

        # Checks is expanded
        tip_btn_text = tip_btn.cget("text")
        is_expanded = tip_btn_text == "-"

        # Toggle the expansion state
        if tip_btn:
            tip_btn.configure(text="+" if is_expanded else "-")

        # Updates the plan label
        if is_expanded:
            part_number = plan_data.get('part_number', 'N/A')
            plan_label.configure(text=f"{part_number}")
        else:
            details = self.format_plan_details(plan_data)
            plan_label.configure(text=details)

    def format_plan_details(self, plan_data):

        part_number = plan_data.get('part_number', 'N/A')
        details_text = f"🏷 {part_number}\n"
        details_text += f"• Meta: {plan_data.get('meta_producao', 'N/A')} un.\n"

        capacities = plan_data.get('capacidades', {})
        if capacities:
            details_text += "• Capacidades:"
            for ops, capacity in capacities.items():
                details_text += f" {ops}:{capacity}\n,"
            details_text = details_text[:-1]

        return details_text

    def delete_plan(self, plan_file):
        """Delete a specific plan file"""
        try:
            plan_path = os.path.join("plans", plan_file)
            if os.path.exists(plan_path):
                result = messagebox.askyesno("Confirmação", f"Tem a certeza que deseja eliminar o plano {plan_file}?")
                if result:
                    os.remove(plan_path)
                    self.create_saved_plans_view()
                    messagebox.showinfo("Sucesso", "Plano eliminado com sucesso.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao eliminar o plano: {str(e)}")

    def delete_gama_plans(self, month_year, linha, gama):
        """Delete all plans for a specific gama"""
        try:
            month_year = self.format_month_year_filename(month_year)
            # Count plans to delete
            count = 0
            files_to_delete = []
            for file in os.listdir("plans"):
                if file.endswith(".json") and month_year.replace(" ", "_") in file and linha in file and gama in file:
                    files_to_delete.append(file)
                    count += 1

            if count > 0:
                result = messagebox.askyesno("Confirmação",
                                             f"Tem a certeza que deseja eliminar todos os {count} planos da gama {gama}?")
                if result:
                    for file in files_to_delete:
                        os.remove(os.path.join("plans", file))
                    self.create_saved_plans_view()
                    messagebox.showinfo("Sucesso", f"{count} planos eliminados com sucesso.")
            else:
                messagebox.showinfo("Informação", "Não foram encontrados planos para eliminar.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao eliminar os planos: {str(e)}")

    def delete_linha_plans(self, month_year, linha):
        """Delete all plans for a specific linha"""
        try:

            month_year = self.format_month_year_filename(month_year)

            # Count plans to delete
            count = 0
            files_to_delete = []
            for file in os.listdir("plans"):
                if file.endswith(".json") and month_year.replace(" ", "_") in file and linha in file:
                    files_to_delete.append(file)
                    count += 1

            if count > 0:
                result = messagebox.askyesno("Confirmação",
                                             f"Tem a certeza que deseja eliminar todos os {count} planos da linha {linha}?")
                if result:
                    for file in files_to_delete:
                        os.remove(os.path.join("plans", file))
                    self.create_saved_plans_view()
                    messagebox.showinfo("Sucesso", f"{count} planos eliminados com sucesso.")
            else:
                messagebox.showinfo("Informação", "Não foram encontrados planos para eliminar.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao eliminar os planos: {str(e)}")

    def delete_month_year_plans(self, month_year):
        """Delete all plans for a specific month/year"""
        try:

            month_year = self.format_month_year_filename(month_year)

            # Count plans to delete
            count = 0
            files_to_delete = []
            for file in os.listdir("plans"):
                if file.endswith(".json") and month_year.replace(" ", "_") in file:
                    files_to_delete.append(file)
                    count += 1

            if count > 0:
                result = messagebox.askyesno("Confirmação",
                                             f"Tem a certeza que deseja eliminar todos os {count} planos de {month_year}?")
                if result:
                    for file in files_to_delete:
                        os.remove(os.path.join("plans", file))
                    self.create_saved_plans_view()
                    messagebox.showinfo("Sucesso", f"{count} planos eliminados com sucesso.")
            else:
                messagebox.showinfo("Informação", "Não foram encontrados planos para eliminar.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao eliminar os planos: {str(e)}")

    def format_month_year_filename(self, month_year):
        # "Outubro 2025" -> "2025_Outubro"
        parts = month_year.split(" ")
        if len(parts) == 2:
            month, year = parts
            return f"{year} {month}"

    def add_linha(self, linha_key):

        # Extract month/year and linha from the key
        month_year, linha = linha_key.split("_", 1)

        # Check if the linha already exists in the saved plans
        planos_da_linha = {}
        saved_plans = self.load_saved_plans()

        if month_year in saved_plans and linha in saved_plans[month_year]:
            # Armazenar os dados da linha
            self.selected_line_data = {
                "month_year": month_year,
                "linha": linha,
                "gamas": saved_plans[month_year][linha]
            }

            # Atualizar a interface para mostrar a linha selecionada
            self.update_selected_line_display()

            # Mostrar uma mensagem de confirmação
            messagebox.showinfo("Linha Selecionada", f"Linha {linha} de {month_year} selecionada para simulação.")

    def update_selected_line_display(self):
        """Atualiza a exibição da linha selecionada no painel de simulação"""

        # Limpar o frame da linha selecionada
        for widget in self.selected_line_frame.winfo_children():
            widget.destroy()

        # Verificar se há uma linha selecionada
        if not self.selected_line_data:
            # Mostrar o placeholder se nenhuma linha estiver selecionada
            self.line_placeholder = CTkLabel(self.selected_line_frame,
                                             text="Escolha uma linha para simular",
                                             fg_color=("#E5E5E5", "#333333"),
                                             corner_radius=6,
                                             height=100)
            self.line_placeholder.pack(fill="both", expand=True, padx=10, pady=10)
            return

        # Criar um frame para mostrar as informações da linha
        info_frame = CTkScrollableFrame(self.selected_line_frame)
        info_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Adicionar o cabeçalho com mês/ano e linha
        header = CTkLabel(info_frame,
                          text=f"🏭 Linha: {self.selected_line_data['linha']} - {self.selected_line_data['month_year']}",
                          font=CTkFont(weight="bold"))
        header.pack(fill="x", padx=5, pady=5)

        # Contador de gamas e planos
        num_gamas = len(self.selected_line_data["gamas"])
        total_planos = sum(len(gama_data) for gama_data in self.selected_line_data["gamas"].values())

        stats = CTkLabel(info_frame,
                         text=f"📊 {num_gamas} gamas | {total_planos} planos disponíveis")
        stats.pack(fill="x", padx=5, pady=5)

        # Adicionar separador
        separator = CTkFrame(info_frame, height=1, fg_color=("gray70", "gray30"))
        separator.pack(fill="x", padx=10, pady=10)

        # Mostrar as gamas e seus planos
        for gama, planos in self.selected_line_data["gamas"].items():
            # Frame para a gama
            gama_frame = CTkFrame(info_frame)
            gama_frame.pack(fill="x", padx=5, pady=3)

            # Cabeçalho da gama
            gama_label = CTkLabel(gama_frame,
                                  text=f"📦 Gama: {gama}",
                                  font=CTkFont(weight="bold"))
            gama_label.pack(fill="x", padx=5, pady=3)

            # Listar os planos
            for part_number, plan_data in planos.items():
                # Frame para o plano
                plan_frame = CTkFrame(gama_frame, fg_color=("#F8F8F8", "#1E1E1E"))
                plan_frame.pack(fill="x", padx=10, pady=2)

                # Detalhes do plano
                meta = plan_data.get("meta_producao", "N/A")

                plan_label = CTkLabel(plan_frame,
                                      text=f"🏷️ {part_number} - Meta: {meta} unidades",
                                      anchor="w")
                plan_label.pack(fill="x", padx=5, pady=2)

        # Botão para limpar seleção
        clear_btn = CTkButton(info_frame,
                              text="❌ Limpar seleção",
                              command=self.clear_selected_line)
        clear_btn.pack(fill="x", padx=5, pady=10)

    def clear_selected_line(self):
        """Limpa a linha selecionada"""
        self.selected_line_data = None
        self.update_selected_line_display()

    def show_import_selection_dialog(self, plans_data):

        # Close any existing import window
        if hasattr(self, "import_window") and self.import_window and self.import_window.winfo_exists():
            self.import_window.destroy()

        # Create selection window
        self.import_window = CTkToplevel(self)
        self.import_window.title("Selecionar Planos para Importar")
        self.import_window.geometry("500x600")
        self.import_window.withdraw()

        # Initialize IMPORT-SPECIFIC data structures (separate from saved plans)
        self.import_data = {
            "plans_data": plans_data,
            "organized_plans": {},
            "selection_state": {
                "month_years": {},
                "linhas": {},
                "gamas": {},
                "plans": {}
            },
            "expanded_states": {
                "month_years": {},
                "linhas": {},
                "gamas": {}
            },
            "widget_refs": {}
        }

        # Create content frame
        content_frame = CTkFrame(self.import_window)
        content_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Create scrollable frame
        scroll_frame = CTkScrollableFrame(content_frame)
        scroll_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Organize IMPORT plans by month_year → linha → gama (consistent with saved plans)
        for month_year, plans in plans_data.items():
            self.import_data["organized_plans"][month_year] = {}

            for plan_key, plan_data in plans.items():

                # Update loading window
                self.loading_window.update_counter(
                    f"Organizando planos para importação... {len(self.import_data['organized_plans'][month_year])} planos processados")

                linha = plan_data.get("linha", "Unknown")
                gama = plan_data.get("gama", "Unknown")

                if linha not in self.import_data["organized_plans"][month_year]:
                    self.import_data["organized_plans"][month_year][linha] = {}

                if gama not in self.import_data["organized_plans"][month_year][linha]:
                    self.import_data["organized_plans"][month_year][linha][gama] = {}

                self.import_data["organized_plans"][month_year][linha][gama][plan_key] = plan_data

        # Build the import tree (same structure as saved plans for consistency)
        def sort_key(month_year):
            month, year = month_year.rsplit(' ', 1)
            months_order = {
                "Janeiro": "01", "Fevereiro": "02", "Março": "03", "Abril": "04",
                "Maio": "05", "Junho": "06", "Julho": "07", "Agosto": "08",
                "Setembro": "09", "Outubro": "10", "Novembro": "11", "Dezembro": "12"
            }
            return f"{year}-{months_order.get(month, '13')}"

        # Build the tree once with consistent hierarchy
        for month_year in sorted(plans_data.keys(), key=sort_key, reverse=True):

            # Create month/year frame
            my_frame = CTkFrame(scroll_frame, fg_color=("#D0D0D0", "#1A1A1A"), corner_radius=8)
            my_frame.pack(fill="x", pady=5, padx=5)

            # Create header with checkbox
            my_header = CTkFrame(my_frame, fg_color="transparent")
            my_header.pack(fill="x")

            # Checkbox for month/year
            my_var = tk.BooleanVar(value=self.import_data["selection_state"]["month_years"].get(month_year, False))
            my_cb = CTkCheckBox(my_header, text="", variable=my_var, width=20,
                                command=lambda m=month_year: self.toggle_import_selection("month_years", m))
            my_cb.pack(side="left", padx=5)
            self.import_data["widget_refs"][f"month_year_cb_{month_year}"] = (my_cb, my_var)

            # Expansion arrow
            is_expanded = self.import_data["expanded_states"]["month_years"].get(month_year, False)
            arrow = "▼" if is_expanded else "▶"
            arrow_label = CTkLabel(my_header, text=arrow, width=20)
            arrow_label.pack(side="left", padx=5)
            self.import_data["widget_refs"][f"arrow_{month_year}"] = arrow_label

            # Month/Year label with count of plans
            plan_count = len(plans_data[month_year])
            my_label = CTkLabel(my_header, text=f"📅 {month_year} ({plan_count} planos)",
                                font=CTkFont(weight="bold"), anchor="w")
            my_label.pack(side="left", fill="x", expand=True, pady=5)

            # Create container for linhas
            linha_container = CTkFrame(my_frame, fg_color="transparent")
            if is_expanded:
                linha_container.pack(fill="x", padx=20)
            self.import_data["widget_refs"][f"container_{month_year}"] = linha_container

            # Bind click event for expansion
            for widget in [arrow_label, my_label]:
                widget.bind("<Button-1>", lambda e, m=month_year: self.toggle_import_expansion("month_years", m))

            # Create linhas
            linhas = sorted(self.import_data["organized_plans"][month_year].keys())
            total_linhas = len(linhas)
            for idx, linha in enumerate(linhas):

                # Update loading window
                self.loading_window.update_counter(
                    f"A carregar {month_year} - {linha} \n Linha {idx + 1} de {total_linhas}")

                linha_key = f"{month_year}_{linha}"

                # Create linha frame
                linha_frame = CTkFrame(linha_container, fg_color=("#E5E5E5", "#252525"), corner_radius=8)
                linha_frame.pack(fill="x", pady=2)

                # Create linha header
                linha_header = CTkFrame(linha_frame, fg_color="transparent")
                linha_header.pack(fill="x")

                # Checkbox for linha
                linha_var = tk.BooleanVar(value=self.import_data["selection_state"]["linhas"].get(linha_key, False))
                linha_cb = CTkCheckBox(linha_header, text="", variable=linha_var, width=20,
                                       command=lambda l=linha_key: self.toggle_import_selection("linhas", l))
                linha_cb.pack(side="left", padx=5)
                self.import_data["widget_refs"][f"linha_cb_{linha_key}"] = (linha_cb, linha_var)

                # Expansion arrow
                linha_expanded = self.import_data["expanded_states"]["linhas"].get(linha_key, False)
                linha_arrow = "▼" if linha_expanded else "▶"
                linha_arrow_label = CTkLabel(linha_header, text=linha_arrow, width=20)
                linha_arrow_label.pack(side="left", padx=5)
                self.import_data["widget_refs"][f"arrow_linha_{linha_key}"] = linha_arrow_label

                # Label
                gama_count = len(self.import_data["organized_plans"][month_year][linha])
                linha_label = CTkLabel(linha_header, text=f"🏭 {linha} ({gama_count} gamas)", anchor="w")
                linha_label.pack(side="left", fill="x", expand=True, pady=5)

                # Container for gamas
                gama_container = CTkFrame(linha_frame, fg_color="transparent")
                if linha_expanded:
                    gama_container.pack(fill="x", padx=20)
                self.import_data["widget_refs"][f"container_linha_{linha_key}"] = gama_container

                # Bind expansion events
                for widget in [linha_arrow_label, linha_label]:
                    widget.bind("<Button-1>", lambda e, l=linha_key: self.toggle_import_expansion("linhas", l))

                # Create gamas
                for gama in sorted(self.import_data["organized_plans"][month_year][linha].keys()):

                    gama_key = f"{month_year}_{linha}_{gama}"

                    # Create gama frame
                    gama_frame = CTkFrame(gama_container, fg_color=("#EFEFEF", "#303030"), corner_radius=8)
                    gama_frame.pack(fill="x", pady=2)

                    # Create gama header
                    gama_header = CTkFrame(gama_frame, fg_color="transparent")
                    gama_header.pack(fill="x")

                    # Checkbox for gama
                    gama_var = tk.BooleanVar(value=self.import_data["selection_state"]["gamas"].get(gama_key, False))
                    gama_cb = CTkCheckBox(gama_header, text="", variable=gama_var, width=20,
                                          command=lambda g=gama_key: self.toggle_import_selection("gamas", g))
                    gama_cb.pack(side="left", padx=5)
                    self.import_data["widget_refs"][f"gama_cb_{gama_key}"] = (gama_cb, gama_var)

                    # Expansion arrow
                    gama_expanded = self.import_data["expanded_states"]["gamas"].get(gama_key, False)
                    gama_arrow = "▼" if gama_expanded else "▶"
                    gama_arrow_label = CTkLabel(gama_header, text=gama_arrow, width=20)
                    gama_arrow_label.pack(side="left", padx=5)
                    self.import_data["widget_refs"][f"arrow_gama_{gama_key}"] = gama_arrow_label

                    # Label
                    part_count = len(self.import_data["organized_plans"][month_year][linha][gama])
                    gama_label = CTkLabel(gama_header, text=f"📦 {gama} ({part_count} Part Number)", anchor="w")
                    gama_label.pack(side="left", fill="x", expand=True, pady=5)

                    # Container for part numbers
                    part_container = CTkFrame(gama_frame, fg_color="transparent")
                    if gama_expanded:
                        part_container.pack(fill="x", padx=20)
                    self.import_data["widget_refs"][f"container_gama_{gama_key}"] = part_container

                    # Bind expansion events
                    for widget in [gama_arrow_label, gama_label]:
                        widget.bind("<Button-1>", lambda e, g=gama_key: self.toggle_import_expansion("gamas", g))

                    # Create part numbers
                    for part_key in sorted(self.import_data["organized_plans"][month_year][linha][gama].keys()):

                        part_data = self.import_data["organized_plans"][month_year][linha][gama][part_key]
                        part_number = part_data.get("part_number", "Unknown")
                        plan_fullkey = f"{month_year}_{part_key}"

                        # Create part number frame
                        part_frame = CTkFrame(part_container, fg_color=("#F5F5F5", "#353535"), corner_radius=8)
                        part_frame.pack(fill="x", pady=2)

                        # Create part header
                        part_header = CTkFrame(part_frame, fg_color="transparent")
                        part_header.pack(fill="x", pady=2)

                        # Checkbox for part number
                        part_var = tk.BooleanVar(
                            value=self.import_data["selection_state"]["plans"].get(plan_fullkey, False))
                        part_cb = CTkCheckBox(part_header, text="", variable=part_var, width=20,
                                              command=lambda p=plan_fullkey: self.toggle_import_selection("plans", p))
                        part_cb.pack(side="left", padx=5)
                        self.import_data["widget_refs"][f"plan_cb_{plan_fullkey}"] = (part_cb, part_var)

                        # Part number label with quantity
                        quantity = int(part_data.get("quantidade", 0))
                        part_label = CTkLabel(part_header, text=f"🏷 {part_number} ({quantity} unidades)", anchor="w")
                        part_label.pack(side="left", fill="x", expand=True, pady=5)

                        # Add details section
                        details_frame = CTkFrame(part_frame, fg_color="transparent")
                        details_frame.pack(fill="x", padx=20, pady=(0, 5))

                        # Display max operators
                        max_ops = part_data.get("max_operadores", "N/A")
                        max_ops_label = CTkLabel(details_frame, text=f"Máx. operadores: {max_ops}",
                                                 font=("Helvetica", 10), anchor="w")
                        max_ops_label.pack(fill="x", anchor="w", pady=1)

                        # Display capacities
                        capacities = part_data.get("capacidades", {})
                        if capacities:
                            caps_text = "Capacidades (pçs/h): "
                            caps_list = []
                            for ops, cap in sorted(capacities.items(), key=lambda x: int(x[0])):
                                caps_list.append(f"{ops} ops: {cap}")
                            caps_text += " | ".join(caps_list)

                            caps_label = CTkLabel(details_frame, text=caps_text, font=("Helvetica", 10),
                                                  anchor="w", wraplength=280)
                            caps_label.pack(fill="x", anchor="w", pady=1)

        # Add buttons at the bottom - these should appear below the scrollable frame
        button_frame = CTkFrame(self.import_window)
        button_frame.pack(fill="x", pady=10, padx=10)

        cancel_btn = CTkButton(button_frame, text="Cancelar", command=self.cleanup_import_data)
        cancel_btn.pack(side="left", padx=10)

        import_btn = CTkButton(button_frame, text="Importar Selecionados", command=self.import_selected_plans)
        import_btn.pack(side="right", padx=10)

        self.import_window.deiconify()
        self.import_window.grab_set()

    def import_selected_plans(self):

        plans_data_to_import = {}

        self.loading_window = LoadingWindow(self, title="Importando Planos Selecionados")

        for month_year in self.import_data.get("organized_plans", {}):

            # Create container for selected plans in this month/year
            plans_data_to_import[month_year] = {}

            # Process each linha
            for linha in self.import_data["organized_plans"][month_year]:

                linha_key = f"{month_year}_{linha}"
                linha_selected = self.import_data["selection_state"]["linhas"].get(linha_key, False)

                self.loading_window.update_counter(f"A importar {month_year} - {linha}")

                # Process each gama
                for gama in self.import_data["organized_plans"][month_year][linha]:

                    gama_key = f"{month_year}_{linha}_{gama}"
                    gama_selected = self.import_data["selection_state"]["gamas"].get(gama_key, False)

                    # Process each part number
                    for part_key in self.import_data["organized_plans"][month_year][linha][gama]:
                        plan_fullkey = f"{month_year}_{part_key}"
                        plan_selected = self.import_data["selection_state"]["plans"].get(plan_fullkey, False)

                        # If plan is selected at any level
                        if plan_selected or linha_selected or gama_selected:
                            # Add to filtered data
                            plans_data_to_import[month_year][part_key] = \
                                self.import_data["organized_plans"][month_year][linha][gama][part_key]

            # Remove month/year if no plans were selected
            if not plans_data_to_import[month_year]:
                del plans_data_to_import[month_year]

        # Process the filtered plans
        if plans_data_to_import:
            self.process_selected_imports(plans_data_to_import)
        else:
            messagebox.showinfo("Importação", "Nenhum plano foi selecionado para importação.")

    def cleanup_import_data(self):
        """Clean up import-specific data only"""
        # Clear ONLY import data to free memory
        self.import_data = {
            "plans_data": {},
            "organized_plans": {},
            "selection_state": {
                "month_years": {},
                "gamas": {},
                "linhas": {},
                "plans": {}
            },
            "expanded_states": {
                "month_years": {},
                "gamas": {},
                "linhas": {}
            }
        }

        if self.import_window and self.import_window.winfo_exists():
            self.import_window.destroy()
            self.import_window = None

    ############################################

class SettingsWindow(CTkToplevel):

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("Settings")

        # Set to be on top of the parent window
        self.transient(parent)
        self.grab_set()

        self.input_fg_color = ("#F9F9FA", "#343638")

        # Track expanded sections
        self.expanded = {
            "shift_times": False,
            "section2": False,
            "section3": False,
            "section4": False,
            "section5": False,
            "resolution": False
        }

        # Create main container frame
        main_frame = CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Create scrollable content frame
        self.content_frame = CTkScrollableFrame(main_frame, width=330, height=280)
        self.content_frame.pack(fill="both", expand=True)

        # Create settings rows
        self.create_settings_rows()

        # Set window size and position
        window_width = 350
        window_height = 300

        # Center the window relative to parent
        x = parent.winfo_x() + (parent.winfo_width() - window_width) // 2
        y = parent.winfo_y() + (parent.winfo_height() - window_height) // 2
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.resizable(False, False)

    def create_settings_rows(self):
        # Clear existing widgets
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # Create section rows with alternating colors
        self.create_section_row("⏱️ Tempo dos Turnos", "shift_times", 0, self.toggle_shift_times)
        self.create_section_row(" Resolução de Ecrã", "resolution",1, self.toggle_resolutions)

    def create_section_row(self, title, section_id, index, command):
        # Determine background color based on index
        bg_color = ("#2B2B2B", "#1E1E1E") if index % 2 == 0 else ("#333333", "#262626")

        # Create row frame - thinner design
        row_frame = CTkFrame(self.content_frame, fg_color=bg_color)
        row_frame.pack(fill="x", pady=1)

        # Create label that changes color on hover
        label = CTkLabel(row_frame, text=title, font=("Arial", 14), anchor="w", padx=10, width=300)
        label.pack(side="left", fill="x", expand=True, pady=8, padx=8)

        # Create arrow indicator
        arrow = "▼" if self.expanded[section_id] else "▶"
        arrow_label = CTkLabel(row_frame, text=arrow, font=("Arial", 14))
        arrow_label.pack(side="right", padx=8)

        # Bind hover events for color change
        def on_enter(e):
            label.configure(text_color=("#3B8ED0", "#1F6AA5"))

        def on_leave(e):
            label.configure(text_color=("gray90", "gray90"))

        # Bind events to all elements
        for element in [row_frame, label, arrow_label]:
            element.bind("<Enter>", on_enter)
            element.bind("<Leave>", on_leave)
            element.bind("<Button-1>", lambda e: command())

        # If section is expanded, show its content
        if self.expanded[section_id]:
            # Show content based on section ID
            if section_id == "shift_times":
                self.create_shift_times_content()
            if section_id == "resolution":
                self.create_resolutions_content()

    
    def toggle_resolutions(self):
        self.expanded["resolution"] = not self.expanded["resolution"]
        self.create_resolutions_content()

    def create_resolutions_content(self):
        # Content frame
        content_frame = CTkFrame(self.content_frame, fg_color=("#444444", "#333333"))
        content_frame.pack(fill="x", pady=(0, 4), padx=4)

        self.resolutions = [f"{w}x{h}" for w, h in FOUR_THREE_RESOLUTIONS]
        self.selected_res = tk.StringVar(value=self.resolutions[0])
        self.res_dropdown = CTkOptionMenu(
            content_frame,
            values=self.resolutions,
            variable=self.selected_res
        )
        self.res_dropdown.pack(pady=10)

        # Buttons
        btn_frame = CTkFrame(content_frame, fg_color="transparent")
        btn_frame.pack(fill="x", pady=8, padx=8)
        self.apply_button = CTkButton(
            btn_frame,
            text="Aplicar",
            command=self.apply_resolution
        )
        self.apply_button.pack(pady=10)

    def apply_resolution(self):
        self.parent.geometry(self.selected_res.get())
        self.res_dropdown.configure(values=self.resolutions)

    def create_shift_times_content(self):
        # Content frame
        content_frame = CTkFrame(self.content_frame, fg_color=("#444444", "#333333"))
        content_frame.pack(fill="x", pady=(0, 4), padx=4)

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

    def toggle_shift_times(self):
        self.expanded["shift_times"] = not self.expanded["shift_times"]
        self.create_settings_rows()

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

    def load_settings(self):
        try:
            if os.path.exists("cache/cache.json"):
                with open("cache/cache.json", "r") as f:
                    data = json.load(f)
                    self.shift_times = data.get("shift_times", {"T1": T1, "T2": T2, "T3": T3})
        except Exception as e:
            print(f"Error loading settings: {e}")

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

            # Write updated cache to file
            with open(cache_path, "w") as f:
                json.dump(cache, f, indent=4)

        except Exception as e:
            print(f"Error saving settings: {e}")


class LoadingWindow(CTkToplevel):

    def __init__(self, parent, title="A carregar", message="Aguarde..."):
        super().__init__(parent)
        self.parent = parent

        # Create a top-level window
        self.title(title)

        # Set to be on top of the parent window
        self.transient(parent)
        self.grab_set()

        # Initialize animation variables
        self.gif_frames = []
        self.current_frame = 0
        self.animation_thread = None
        self.stop_animation = False
        self.thread_lock = threading.Lock()

        # Create main container frame
        self.main_frame = CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.message_label = CTkLabel(
            self.main_frame,
            text=message,
            font=CTkFont(size=18, weight="bold"),
            wraplength=350
        )
        self.message_label.pack(pady=(5, 15))

        self.counter_label = CTkLabel(
            self.main_frame,
            text="",
            font=CTkFont(size=16),
            anchor="center",
            wraplength=300,
            justify="center"
        )
        self.counter_label.pack(pady=(0, 10), padx=10, fill="x")

        # Set window size and position
        window_width = 400
        window_height = 200

        # Center the window relative to parent
        x = parent.winfo_x() + (parent.winfo_width() - window_width) // 2
        y = parent.winfo_y() + (parent.winfo_height() - window_height) // 2
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.resizable(False, False)

        # Start animation in thread
        self.update()

    def update_counter(self, text):
        if hasattr(self, 'counter_label') and self.counter_label.winfo_exists():
            self.counter_label.configure(text=text)
            self.update_idletasks()  # Force immediate UI update

    def close(self):
        # Release grab and destroy window
        self.grab_release()
        self.destroy()



if __name__ == '__main__':
    app = ProductionPlanner()
    app.mainloop()
