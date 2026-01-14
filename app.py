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
from control import *
from data import *
from gui import *
from constants import *

set_appearance_mode("System")
set_default_color_theme("blue")
set_widget_scaling(1.0)


class ProductionPlanner(CTk):

    def __init__(self):
        super().__init__()
        # Loads the application settings
        self.load_settings()
        # Title and geometry
        self.title("Production Planner")
        self.geometry(self.selected_res)
        self.resizable(False, False)

        # Initialize shift times
        self.shift_times = {"T1": T1, "T2": T2, "T3": T3}

        # References to various windows (all the rest are for sure created in create_widgets)
        self.settings_window = None  # Reference to settings window
        self.export_window = None  # Reference to export window if
        self.import_window = None  # Reference to import window if open
        self.loading_window = None  # Reference to loading window if open
        self.selected_line_data = None  # Reference to selected line data for simulation
        self.tooltip_window = None  # Reference to tooltip window if open

        # Create the main window
        self.create_widgets()

    def load_settings(self):
        # Load settings from a JSON file or set defaults
        if os.path.exists("cache/cache.json"):
            with open("cache/cache.json", "r") as f:
                data = json.load(f)
                self.shift_times = data.get("shift_times", {"T1": T1, "T2": T2, "T3": T3})
                self.selected_res = data.get("selected_resolution", "1280x960")
        else:
            self.shift_times = {"T1": T1, "T2": T2, "T3": T3}
            self.selected_res = DEFAULT_RESOLUTION

    def create_widgets(self):
        self.top_separator = TopContainer(self)
        self.settings_button = SettingsWindowButton(self)
        self.main_container = MainContainer(self)


if __name__ == '__main__':
    app = ProductionPlanner()
    app.mainloop()
