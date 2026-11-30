"""Read two-way ANOVA measurements from an Excel workbook."""

import math
import re
import zipfile
from typing import BinaryIO

import pandas as pd
from openpyxl.utils.exceptions import InvalidFileException


def load_excel_data(
    source: str | BinaryIO,
) -> list[dict[str, str | float]]:
    try:
        frame = pd.read_excel(
            source, sheet_name=0, engine="openpyxl", header=None
        )
    except (
        ImportError,
        InvalidFileException,
        OSError,
        ValueError,
        zipfile.BadZipFile,
    ) as error:
        raise ValueError(f"Could not read the Excel file: {error}") from error

    aliases = {
        "group": {"group", "groups", "groupname", "groupsname"},
        "treatment": {
            "treatment",
            "treatments",
            "treatmentname",
            "treatmentsname",
            "condition",
            "conditions",
        },
    }

    def normalize(value: object) -> str:
        return re.sub(r"[^a-z0-9]", "", str(value).casefold())

    header_row = None
    header_names: list[str] = []
    group_column = treatment_column = None
    for row_index in range(min(len(frame), 10)):
        names = [normalize(value) for value in frame.iloc[row_index]]
        group_matches = [
            index
            for index, name in enumerate(names)
            if name in aliases["group"]
        ]
        treatment_matches = [
            index
            for index, name in enumerate(names)
            if name in aliases["treatment"]
        ]
        if group_matches and treatment_matches:
            header_row = row_index
            header_names = names
            group_column = group_matches[0]
            treatment_column = treatment_matches[0]
            break

    if header_row is None:
        detected_rows = [
            " | ".join(
                str(value).strip()
                for value in frame.iloc[index]
                if not pd.isna(value)
            )
            for index in range(min(len(frame), 10))
        ]
        detected = "; ".join(row for row in detected_rows if row) or "(empty sheet)"
        raise ValueError(
            "Could not find Group and Treatment headers in the first 10 rows "
            "of the first worksheet. Accepted names include Group/Groups and "
            "Treatment/Treatments. Headers found: "
            f"{detected}"
        )

    measurement_columns = [
        index
        for index, name in enumerate(header_names)
        if re.fullmatch(r"(measurement|replicate)\d+", name)
        or name in {"measurement", "replicate", "value"}
    ]
    if not measurement_columns:
        raise ValueError(
            "Add measurement columns named Measurement 1, Measurement 2, "
            "and so on (Replicate 1, Replicate 2 also work)."
        )
    if len(measurement_columns) != len(
        set(header_names[index] for index in measurement_columns)
    ):
        raise ValueError("The Excel file has duplicate measurement column names.")

    data: list[dict[str, str | float]] = []
    row_combinations: set[tuple[str, str]] = set()
    for row_number, (_, row) in enumerate(
        frame.iloc[header_row + 1 :].iterrows(), start=header_row + 2
    ):
        group = row.iloc[group_column]
        treatment = row.iloc[treatment_column]
        raw_measurements = [row.iloc[column] for column in measurement_columns]
        if pd.isna(group) and pd.isna(treatment) and all(
            pd.isna(value) for value in raw_measurements
        ):
            continue
        if pd.isna(group) or pd.isna(treatment):
            raise ValueError(
                f"Row {row_number} has a blank group or treatment name."
            )

        group_name = str(group).strip()
        treatment_name = str(treatment).strip()
        if not group_name or not treatment_name:
            raise ValueError(
                f"Row {row_number} has a blank group or treatment name."
            )
        combination = (group_name, treatment_name)
        if combination in row_combinations:
            raise ValueError(
                f"Row {row_number} repeats {group_name} / {treatment_name}. "
                "Put replicates in separate Measurement columns on one row."
            )
        row_combinations.add(combination)

        row_measurements = []
        for column_index, raw_measurement in zip(
            measurement_columns, raw_measurements
        ):
            if pd.isna(raw_measurement):
                continue
            column_name = str(frame.iloc[header_row, column_index]).strip()
            try:
                measurement = float(raw_measurement)
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"{column_name} in row {row_number} must be a number or blank."
                ) from error
            if not math.isfinite(measurement):
                raise ValueError(
                    f"{column_name} in row {row_number} must be a finite number."
                )
            row_measurements.append(measurement)
        if not row_measurements:
            raise ValueError(
                f"Row {row_number} needs at least one measurement."
            )
        for measurement in row_measurements:
            data.append(
                {
                    "Group": group_name,
                    "Treatment": treatment_name,
                    "Measurement": measurement,
                }
            )

    if not data:
        raise ValueError("The first worksheet has no measurement rows.")

    groups = {str(row["Group"]) for row in data}
    treatments = {str(row["Treatment"]) for row in data}
    if len(groups) < 2 or len(treatments) < 2:
        raise ValueError(
            "The file must contain at least two groups and two treatments."
        )
    missing_combinations = [
        (group, treatment)
        for group in sorted(groups)
        for treatment in sorted(treatments)
        if (group, treatment) not in row_combinations
    ]
    if missing_combinations:
        missing_labels = ", ".join(
            f"{group} / {treatment}"
            for group, treatment in missing_combinations
        )
        raise ValueError(
            "Every group must have measurements for every treatment. "
            f"Missing: {missing_labels}."
        )
    return data
