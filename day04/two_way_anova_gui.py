"""Tkinter desktop interface for the two-way ANOVA program."""

import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from excel_import import load_excel_data
from two_way_anova import analyze


class AnovaApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Two-way ANOVA")
        self.root.geometry("900x900")
        self.root.minsize(720, 640)
        self.style = ttk.Style(root)
        if "clam" in self.style.theme_names():
            self.style.theme_use("clam")
        self.theme_name = "light"
        self.excel_path = tk.StringVar()
        self.measurement_fields: list[
            tuple[str, str, ttk.Entry]
        ] = []

        container = ttk.Frame(root, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(4, weight=1)

        header = ttk.Frame(container)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(
            header,
            text="Two-way ANOVA",
            font=("Segoe UI", 20, "bold"),
        ).grid(row=0, column=0, sticky="w")
        self.theme_button = ttk.Button(
            header,
            text="Use dark theme",
            command=self.toggle_theme,
        )
        self.theme_button.grid(row=0, column=1, sticky="e")
        ttk.Label(
            container,
            text=(
                "Enter factor names, create a field for each combination, "
                "and enter independent measurements separated by commas."
            ),
            wraplength=820,
        ).grid(row=1, column=0, sticky="w", pady=(4, 16))

        excel = ttk.LabelFrame(container, text="Use an Excel file", padding=10)
        excel.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        excel.columnconfigure(0, weight=1)
        ttk.Label(
            excel,
            text=(
                "Use the first worksheet. Make one row per group-treatment "
                "combination. Headers can say Group or Groups, Treatment or "
                "Treatments, and Measurement 1, Measurement 2, etc. Put "
                "replicates across the row; leave unused measurement cells "
                "blank. Headers may be in the first 10 rows."
            ),
            wraplength=800,
            justify="left",
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        ttk.Button(
            excel, text="Choose .xlsx file...", command=self.choose_excel_file
        ).grid(row=1, column=0, sticky="w")
        ttk.Label(
            excel,
            textvariable=self.excel_path,
            wraplength=540,
        ).grid(row=1, column=1, sticky="ew", padx=8)
        ttk.Button(
            excel,
            text="Analyze Excel file",
            command=self.run_excel_anova,
        ).grid(row=1, column=2, sticky="e")
        ttk.Label(
            excel,
            text=(
                "Each combination needs at least one measurement. "
                "The first worksheet is analyzed."
            ),
            style="Hint.TLabel",
        ).grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))

        setup = ttk.LabelFrame(container, text="Or enter data manually", padding=12)
        setup.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        setup.columnconfigure(1, weight=1)
        setup.columnconfigure(3, weight=1)
        ttk.Label(setup, text="Groups").grid(row=0, column=0, sticky="w")
        self.groups_entry = ttk.Entry(setup)
        self.groups_entry.grid(row=0, column=1, sticky="ew", padx=(8, 16))
        ttk.Label(setup, text="Treatments").grid(row=0, column=2, sticky="w")
        self.treatments_entry = ttk.Entry(setup)
        self.treatments_entry.grid(row=0, column=3, sticky="ew", padx=(8, 16))
        ttk.Button(
            setup,
            text="Create measurement fields",
            command=self.create_measurement_fields,
        ).grid(row=0, column=4, sticky="ew")
        ttk.Label(
            setup,
            text="Separate names with commas, e.g. Control, Knockout",
            style="Hint.TLabel",
        ).grid(row=1, column=0, columnspan=5, sticky="w", pady=(8, 0))

        measurements = ttk.LabelFrame(
            container, text="Measurements (one or more per combination)", padding=8
        )
        measurements.grid(row=4, column=0, sticky="nsew", pady=(0, 12))
        measurements.columnconfigure(0, weight=1)
        measurements.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(measurements, highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            measurements, orient="vertical", command=self.canvas.yview
        )
        self.fields_frame = ttk.Frame(self.canvas)
        self.fields_window = self.canvas.create_window(
            (0, 0), window=self.fields_frame, anchor="nw"
        )
        self.fields_frame.bind(
            "<Configure>",
            lambda _event: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            ),
        )
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(
                self.fields_window, width=event.width
            ),
        )
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.bind_all("<MouseWheel>", self._scroll_measurements)

        results = ttk.LabelFrame(container, text="ANOVA results", padding=10)
        results.grid(row=5, column=0, sticky="ew")
        results.columnconfigure(0, weight=1)
        self.results = ttk.Treeview(
            results,
            columns=("effect", "f", "p", "eta"),
            show="headings",
            height=3,
        )
        self.results.heading("effect", text="Effect")
        self.results.heading("f", text="F statistic")
        self.results.heading("p", text="p-value")
        self.results.heading("eta", text="Partial eta-squared")
        self.results.column("effect", width=200, anchor="w")
        for column in ("f", "p", "eta"):
            self.results.column(column, width=160, anchor="center")
        self.results.grid(row=0, column=0, sticky="ew")
        ttk.Button(
            results, text="Run ANOVA", command=self.run_anova
        ).grid(row=1, column=0, sticky="e", pady=(10, 0))

        explanation = ttk.LabelFrame(
            container, text="What these results mean", padding=10
        )
        explanation.grid(row=6, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(
            explanation,
            text=(
                "ANOVA (analysis of variance) compares average measurements "
                "to test whether groups, treatments, or their interaction "
                "are associated with differences. It assumes independent "
                "observations, approximately normal residuals, and similar "
                "variance across combinations. A significant interaction "
                "means the treatment effect differs by group, so interpret "
                "main effects cautiously. Partial eta-squared is an ANOVA "
                "effect size."
            ),
            wraplength=820,
            justify="left",
        ).grid(row=0, column=0, sticky="w")

        self._apply_theme()

    def toggle_theme(self) -> None:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._apply_theme()

    def _apply_theme(self) -> None:
        if self.theme_name == "dark":
            colors = {
                "page": "#111827",
                "panel": "#1f2937",
                "text": "#f3f4f6",
                "hint": "#cbd5e1",
                "border": "#4b5563",
                "accent": "#2563eb",
                "accent_hover": "#1d4ed8",
                "table_header": "#374151",
                "selected_text": "#ffffff",
            }
            self.theme_button.configure(text="Use light theme")
        else:
            colors = {
                "page": "#f3f6f8",
                "panel": "#ffffff",
                "text": "#17212b",
                "hint": "#52616d",
                "border": "#d5dde4",
                "accent": "#145da0",
                "accent_hover": "#0e477c",
                "table_header": "#edf2f6",
                "selected_text": "#ffffff",
            }
            self.theme_button.configure(text="Use dark theme")

        self.root.configure(background=colors["page"])
        self.style.configure(
            "TFrame",
            background=colors["page"],
        )
        self.style.configure(
            "TLabelframe",
            background=colors["page"],
            foreground=colors["text"],
        )
        self.style.configure(
            "TLabelframe.Label",
            background=colors["page"],
            foreground=colors["text"],
        )
        self.style.configure(
            "TLabel",
            background=colors["page"],
            foreground=colors["text"],
        )
        self.style.configure("Hint.TLabel", foreground=colors["hint"])
        self.style.configure(
            "TButton",
            background=colors["accent"],
            foreground=colors["selected_text"],
            padding=6,
        )
        self.style.map(
            "TButton",
            background=[
                ("active", colors["accent_hover"]),
                ("pressed", colors["accent_hover"]),
            ],
        )
        self.style.configure(
            "TEntry",
            fieldbackground=colors["panel"],
            foreground=colors["text"],
        )
        self.style.configure(
            "Treeview",
            background=colors["panel"],
            fieldbackground=colors["panel"],
            foreground=colors["text"],
        )
        self.style.configure(
            "Treeview.Heading",
            background=colors["table_header"],
            foreground=colors["text"],
        )
        self.style.map(
            "Treeview",
            background=[("selected", colors["accent"])],
            foreground=[("selected", colors["selected_text"])],
        )
        self.style.configure(
            "TScrollbar",
            background=colors["border"],
            troughcolor=colors["page"],
        )
        self.canvas.configure(background=colors["page"])

    def choose_excel_file(self) -> None:
        path = filedialog.askopenfilename(
            parent=self.root,
            title="Choose an Excel workbook",
            filetypes=[("Excel workbook", "*.xlsx")],
        )
        if path:
            self.excel_path.set(path)

    def run_excel_anova(self) -> None:
        path = self.excel_path.get()
        if not path:
            messagebox.showerror(
                "Choose an Excel file",
                "Click 'Choose .xlsx file...' and select your workbook first.",
                parent=self.root,
            )
            return
        try:
            effects = analyze(load_excel_data(path))
        except ValueError as error:
            messagebox.showerror("Could not run ANOVA", str(error), parent=self.root)
            return

        self._show_results(effects)

    def _scroll_measurements(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    @staticmethod
    def _parse_names(value: str, factor: str) -> list[str]:
        names = [name.strip() for name in value.split(",") if name.strip()]
        if len(names) < 2:
            raise ValueError(f"Enter at least two {factor} names.")
        if len(set(names)) != len(names):
            raise ValueError(f"{factor.capitalize()} names must be unique.")
        return names

    def create_measurement_fields(self) -> None:
        try:
            groups = self._parse_names(self.groups_entry.get(), "group")
            treatments = self._parse_names(
                self.treatments_entry.get(), "treatment"
            )
        except ValueError as error:
            messagebox.showerror("Check factor names", str(error), parent=self.root)
            return

        for child in self.fields_frame.winfo_children():
            child.destroy()
        self.measurement_fields.clear()
        for row, (group, treatment) in enumerate(
            (group, treatment)
            for group in groups
            for treatment in treatments
        ):
            ttk.Label(
                self.fields_frame,
                text=f"{group} / {treatment}",
                width=28,
            ).grid(row=row, column=0, sticky="w", padx=(4, 12), pady=5)
            entry = ttk.Entry(self.fields_frame)
            entry.grid(row=row, column=1, sticky="ew", padx=4, pady=5)
            self.fields_frame.columnconfigure(1, weight=1)
            self.measurement_fields.append((group, treatment, entry))
        self.results.delete(*self.results.get_children())
        self.canvas.yview_moveto(0)

    def run_anova(self) -> None:
        if not self.measurement_fields:
            messagebox.showerror(
                "No measurement fields",
                "Enter factor names and create the measurement fields first.",
                parent=self.root,
            )
            return

        data: list[dict[str, str | float]] = []
        try:
            for group, treatment, entry in self.measurement_fields:
                raw_values = entry.get().replace("\n", ",").split(",")
                values = [value.strip() for value in raw_values if value.strip()]
                if not values:
                    raise ValueError(
                        f"Enter at least one measurement for "
                        f"{group} / {treatment}."
                    )
                for value in values:
                    try:
                        measurement = float(value)
                    except ValueError as error:
                        raise ValueError(
                            f"'{value}' is not a valid number for "
                            f"{group} / {treatment}."
                        ) from error
                    if not math.isfinite(measurement):
                        raise ValueError(
                            f"Measurements must be finite numbers "
                            f"({group} / {treatment})."
                        )
                    data.append(
                        {
                            "Group": group,
                            "Treatment": treatment,
                            "Measurement": measurement,
                        }
                    )
            effects = analyze(data)
        except ValueError as error:
            messagebox.showerror("Could not run ANOVA", str(error), parent=self.root)
            return

        self._show_results(effects)

    def _show_results(
        self, effects: list[tuple[str, float, float, float]]
    ) -> None:
        self.results.delete(*self.results.get_children())
        for label, f_statistic, p_value, eta_squared in effects:
            self.results.insert(
                "",
                "end",
                values=(
                    label,
                    f"{f_statistic:.6g}",
                    f"{p_value:.6g}",
                    f"{eta_squared:.6g}",
                ),
            )


def main() -> None:
    root = tk.Tk()
    AnovaApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
