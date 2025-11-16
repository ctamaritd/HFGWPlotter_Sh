"""Helper functions for the high‑frequency gravitational wave plotter.

This module collects a number of utilities used by the Flask/Bokeh
application.  The functions defined here handle data loading, widget
construction and plotting of curves.  The implementations provided here
reproduce the functionality of the original HFGWPlotter_Sh project while
adding support for multiple user supplied curves and line style selection.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from bokeh.models import (
    RangeSlider,
    Slider,
    ColorPicker,
    TextInput,
    RadioButtonGroup,
    CustomJSTickFormatter,
    ColumnDataSource,
    LabelSet,
    FixedTicker,
)



@dataclass
class Data:
    """Container for a single detector curve or user supplied curve.

    Each curve is characterised by its x/y coordinates along with a
    number of visual properties (colour, line width, dash pattern,
    opacity and depth).  Metadata describing the physical category and
    curve category are also stored for later classification.  This
    structure mirrors the original implementation used by
    ``HFGWPlotter_Sh``.
    """

    x_coord: np.ndarray
    y_coord: np.ndarray
    color: str
    linewidth: float
    linestyle: object
    opacity: float
    depth: str
    label: str
    physics_category: str | None
    curve_category: str | None
    comment: str | None
    delta_x: float | None
    delta_y: float | None
    label_angle: float
    label_color: str
    label_size: str
    # Optional lower/upper envelopes for curves with (min, med, max)
    # values at each frequency.  For single-valued curves these remain
    # ``None`` and only ``y_coord`` is used.
    y_min: np.ndarray | None = None
    y_max: np.ndarray | None = None

    @staticmethod
    def load_data(
        file_path: str,
        color: str,
        linewidth: float,
        linestyle: object,
        opacity: float,
        depth: str,
        label: str,
        physics_category: str | None,
        curve_category: str | None,
        comment: str | None,
        delta_x: float | None,
        delta_y: float | None,
        label_angle: float,
        label_color: str,
        label_size: str,
    ) -> "Data":
        """Load a detector or user curve from disk.

        Parameters
        ----------
        file_path : str
            Path to the data file.  Supported formats include plain text
            files and CSV.  An empty string indicates a user supplied
            curve for which fake placeholder data will be generated
            until a real file is uploaded.
        color, linewidth, linestyle, opacity, depth : object
            Visual properties for the curve.  These values are stored in
            the resulting :class:`Data` instance without modification.
        label, physics_category, curve_category, comment : str
            Metadata describing the curve.  ``comment`` may be ``None``.
        delta_x, delta_y, label_angle, label_color, label_size
            Annotation parameters for the curve label.

        Returns
        -------
        Data
            A new :class:`Data` object with loaded coordinates and
            metadata.  For curves that specify three values at each
            frequency (min, med, max), the median is stored in
            :attr:`y_coord` while the lower/upper envelopes are stored
            in :attr:`y_min` and :attr:`y_max`.
        """
        # Default placeholder for user curves
        if not file_path or file_path.strip() == "":
            # Generate a dummy curve spanning a wide frequency range with
            # negligible amplitude.  The application replaces these
            # values once the user uploads a CSV.
            x_coord = 10 ** np.linspace(-18, 21, 100)
            y_coord = np.full_like(x_coord, 1e-200, dtype=float)
            return Data(
                x_coord=x_coord,
                y_coord=y_coord,
                color=color,
                linewidth=linewidth,
                linestyle=linestyle,
                opacity=opacity,
                depth=depth,
                label=label,
                physics_category=physics_category,
                curve_category=curve_category,
                comment=comment,
                delta_x=delta_x,
                delta_y=delta_y,
                label_angle=label_angle,
                label_color=label_color,
                label_size=label_size,
            )

        # Defaults for optional envelopes
        y_min = None
        y_max = None

        # Load from plain text
        if file_path.lower().endswith(".txt"):
            data = np.loadtxt(file_path, dtype=float)
            # Allow for single value or multi-column data:
            #   x   y                -> single valued
            #   x   ymin ymed ymax   -> envelope + median
            if data.ndim >= 2:
                x_coord = data[:, 0].astype(float)
                if data.shape[1] >= 4:
                    y_min = data[:, 1].astype(float)
                    y_coord = data[:, 2].astype(float)  # median
                    y_max = data[:, 3].astype(float)
                else:
                    y_coord = data[:, 1].astype(float)
            else:
                # Single row
                x_coord = np.array([data[0]], dtype=float)
                y_coord = np.array([data[1]], dtype=float)
        elif file_path.lower().endswith(".csv"):
            # Load and sort by x coordinate
            raw = np.genfromtxt(file_path, delimiter=",", dtype=None, encoding=None)
            # If only a single row is present raw may be one dimensional
            if raw.ndim == 1:
                raw = np.array([raw])
            raw = raw[np.argsort(raw[:, 0])]
            x_coord = raw[:, 0].astype(float)
            if raw.shape[1] >= 4:
                y_min = raw[:, 1].astype(float)
                y_coord = raw[:, 2].astype(float)  # median
                y_max = raw[:, 3].astype(float)
            else:
                y_coord = raw[:, 1].astype(float)
            # Correct for MAGO data using angular frequency
            if label in {"MAGO", "MAGO (res)"}:
                x_coord = (1.0 / (2.0 * np.pi)) * x_coord
                if y_min is not None and y_max is not None:
                    y_min = (1.0 / np.sqrt(2.0 * np.pi)) * y_min
                    y_coord = (1.0 / np.sqrt(2.0 * np.pi)) * y_coord
                    y_max = (1.0 / np.sqrt(2.0 * np.pi)) * y_max
                else:
                    y_coord = (1.0 / np.sqrt(2.0 * np.pi)) * y_coord
        else:
            # Unknown format – treat as empty user curve
            x_coord = 10 ** np.linspace(-18, 21, 100)
            y_coord = np.full_like(x_coord, 1e-200, dtype=float)

        return Data(
            x_coord=x_coord,
            y_coord=y_coord,
            color=color,
            linewidth=linewidth,
            linestyle=linestyle,
            opacity=opacity,
            depth=depth,
            label=label,
            physics_category=physics_category,
            curve_category=curve_category,
            comment=comment,
            delta_x=delta_x,
            delta_y=delta_y,
            label_angle=label_angle,
            label_color=label_color,
            label_size=label_size,
            y_min=y_min,
            y_max=y_max,
        )


def load_and_categorize_data(
    detector_data: List[Tuple[str, str, str, str, str, float, object, float, str, str | None, float | None, float | None, float, str, str]]
) -> Tuple[Dict[str, Data], Dict[str, List[str]], Dict[str, List[str]]]:
    """Load all detector curves and classify them by physics and curve type.

    This function iterates over the global ``detector_data`` list defined in
    :mod:`aux.data_files`, loading each entry into a :class:`Data` object and
    building two dictionaries: ``physics_category_dict`` and
    ``curve_category_dict``.  These dictionaries map a category name
    (e.g. ``Existing``, ``Ongoing``, ``Proposed``) to the list of labels
    belonging to that category.  They are used to generate the checkbox
    lists in the HTML template.

    Parameters
    ----------
    detector_data : list of tuples
        The raw specification of all curves.  Each tuple must follow the
        convention used in ``aux.data_files.detector_data``.

    Returns
    -------
    data_instances : dict
        Maps curve labels to :class:`Data` objects containing their
        numerical data and metadata.
    physics_category_dict : dict
        Maps a physics category (``Existing``, ``Ongoing``, ``Proposed``)
        to a list of curve labels belonging to that category.
    curve_category_dict : dict
        Maps a curve category (``Lines``, ``Curves``, ``Areas``, ``SingleFreq``)
        to a list of curve labels belonging to that category.
    """
    data_instances: Dict[str, Data] = {}
    physics_category_dict: Dict[str, List[str]] = {"Existing": [], "Ongoing": [], "Proposed": []}
    curve_category_dict: Dict[str, List[str]] = {"Lines": [], "Curves": [], "Areas": [], "SingleFreq": []}

    for (
        file_path,
        label,
        physics_category,
        curve_category,
        color,
        linewidth,
        linestyle,
        opacity,
        depth,
        comment,
        delta_x,
        delta_y,
        label_angle,
        label_color,
        label_size,
    ) in detector_data:
        data = Data.load_data(
            file_path,
            color,
            linewidth,
            linestyle,
            opacity,
            depth,
            label,
            physics_category,
            curve_category,
            comment,
            delta_x,
            delta_y,
            label_angle,
            label_color,
            label_size,
        )
        data_instances[label] = data
        if physics_category in physics_category_dict:
            physics_category_dict[physics_category].append(label)
        if curve_category in curve_category_dict:
            curve_category_dict[curve_category].append(label)
    return data_instances, physics_category_dict, curve_category_dict


def create_sliders(fig, Shmin: float, Shmax: float):
    """Create the Bokeh widgets controlling the plot ranges, size and user curve.

    Returns a tuple of widgets used by the main application.  Compared to
    the original implementation this version also returns a radio button
    group allowing the selection of the line dash pattern for user
    curves.

    Parameters
    ----------
    fig : bokeh.plotting.figure
        The Bokeh figure for which ranges are being controlled.
    Shmin, Shmax : float
        Minimum and maximum values for the y‑axis range expressed in
        linear units.

    Returns
    -------
    tuple
        The following widgets are returned in order: ``range_slider_x``,
        ``range_slider_y``, ``slider_width``, ``slider_height``,
        ``user_color_picker``, ``user_line_style_selector``,
        ``user_label_input``, ``user_label_size``, ``user_label_x``,
        ``user_label_y`` and ``user_label_angle``.
    """
    # X‑range slider operates on log10 of the frequency range
    range_slider_x = RangeSlider(
        title="Adjust frequency range",
        start=-18.0,
        end=20.0,
        step=1.0,
        value=(np.log10(float(fig.x_range.start)), np.log10(float(fig.x_range.end))),
        format=CustomJSTickFormatter(code="return ((Math.pow(10, tick)).toExponential(0))"),
    )
    # Y‑range slider operates on log10 of the PSD range
    range_slider_y = RangeSlider(
        title=r"Adjust $$S_h$$ range",
        start=-42.0,
        end=-12.0,
        step=1.0,
        value=(np.log10(float(Shmin)), np.log10(float(Shmax))),
        format=CustomJSTickFormatter(code="return ((Math.pow(10., tick)).toExponential(0))"),
    )
    # Figure dimension sliders
    slider_width = Slider(title="Adjust plot width", start=320, end=1920, step=10, value=int(1.61803398875 * 600))
    slider_height = Slider(title="Adjust plot height", start=240, end=1080, step=10, value=600)
    # Primary user curve colour picker
    user_color_picker = ColorPicker(title="Line Color", color="darkred")
    # Primary user curve line style selector
    user_line_style_selector = RadioButtonGroup(
        labels=["solid", "dashed", "dotted", "dotdash"], active=0
    )
    # Label text and size
    user_label_input = TextInput(title="Label", value="My curve")
    user_label_size = TextInput(title="Label Size", value="9pt")
    # Position of the user label in log10 coordinates
    user_label_x = Slider(
        title="x coordinate of label",
        start=-18.0,
        end=20.0,
        step=0.1,
        value=-18.0,
        format=CustomJSTickFormatter(code="return ((Math.pow(10, tick)).toExponential(0))"),
    )
    user_label_y = Slider(
        title="y coordinate of label",
        start=-42.0,
        end=-12.0,
        step=0.1,
        value=-30.0,
        format=CustomJSTickFormatter(code="return ((Math.pow(10, tick)).toExponential(0))"),
    )
    user_label_angle = Slider(
        title="Angle of label (degrees)",
        start=-np.pi,
        end=np.pi,
        step=0.01,
        value=0.0,
        format=CustomJSTickFormatter(code="return (tick * 180 / Math.PI).toFixed(0) + \"\\u00B0\";"),
    )
    # Assign names to widgets for retrieval via Bokeh's JavaScript API.  This
    # facilitates storing and restoring user settings in the front end.  The
    # names should be unique across the document.
    range_slider_x.name = "slider_x"
    range_slider_y.name = "slider_y"
    slider_width.name = "slider_width"
    slider_height.name = "slider_height"
    user_color_picker.name = "user_color_picker"
    user_line_style_selector.name = "user_line_style_selector"
    user_label_input.name = "user_label_input"
    user_label_size.name = "user_label_size"
    user_label_x.name = "user_label_x"
    user_label_y.name = "user_label_y"
    user_label_angle.name = "user_label_angle"
    return (
        range_slider_x,
        range_slider_y,
        slider_width,
        slider_height,
        user_color_picker,
        user_line_style_selector,
        user_label_input,
        user_label_size,
        user_label_x,
        user_label_y,
        user_label_angle,
    )


def create_curves_dict(
    data_instances: Dict[str, Data],
    physics_category_dict: Dict[str, List[str]],
    curve_category_dict: Dict[str, List[str]],
) -> Dict[str, Dict[str, object]]:
    """Construct a dictionary mapping curve labels to arrays and style parameters.

    The Bokeh plot relies on a single :class:`ColumnDataSource` per
    category (curves, lines, areas, single frequency "lollipops").  To
    combine many curves within a single data source, all arrays must
    share the same length; shorter arrays are padded with their final
    value.  This function determines the maximum length in each
    category and constructs appropriately padded arrays.

    Parameters
    ----------
    data_instances : dict
        Maps curve labels to :class:`Data` objects.
    physics_category_dict : dict
        Maps physics categories to lists of curve labels.
    curve_category_dict : dict
        Maps curve categories to lists of curve labels.

    Returns
    -------
    dict
        A dictionary keyed by curve label.  Each value is itself a
        dictionary mapping keys like ``xCurve_label`` or
        ``color_label`` to numpy arrays or scalars describing the
        curve.
    """
    curves_dict: Dict[str, Dict[str, object]] = {}
    # Determine maximum lengths per category
    max_length_curves = 1
    max_length_lines = 1
    max_length_areas = 1
    max_length_lines_poly = 1 # For Lines we plot a closed polygon of length (2*n + 2)
    max_length_single = 1
    for label, data in data_instances.items():
        # Identify category for this label
        category = None
        for cat, labels in curve_category_dict.items():
            if label in labels:
                category = cat
                break
        if category == "Curves":
            max_length_curves = max(max_length_curves, len(data.x_coord))
        elif category == "Lines":
            # polygon length will be 2*n + 2
            max_length_lines_poly = max(max_length_lines_poly, 2*len(data.x_coord) + 2)
        elif category == "Areas":
            max_length_areas = max(max_length_areas, len(data.x_coord))
        elif category == "SingleFreq":
            max_length_single = max(max_length_single, len(data.x_coord))

    # Build dictionary entries for each curve
    for label, data in data_instances.items():
        color_key = f"color_{label}"
        linewidth_key = f"linewidth_{label}"
        linestyle_key = f"linestyle_{label}"
        opacity_key = f"opacity_{label}"
        depth_key = f"depth_{label}"
        annotation_x_key = f"annotation_x_{label}"
        annotation_y_key = f"annotation_y_{label}"
        label_angle_key = f"label_angle_{label}"
        label_color_key = f"label_color_{label}"
        label_size_key = f"label_size_{label}"
        # Determine category
        category = None
        for cat, labels in curve_category_dict.items():
            if label in labels:
                category = cat
                break
        # For lines we want to construct a four‑point polygon to fill under
        # the curve; pad with a tall value to close the shape.
        if category == "Lines":
            x_key = f"x_{label}"
            y_key = f"y_{label}"
            xaux = data.x_coord
            yaux = data.y_coord
            # Append reversed coordinates and starting point to close shape
            xaux_poly = np.append(np.append(xaux, xaux[::-1]), xaux[0])
            yaux_poly = np.append(np.append(yaux, np.full(2, 1e10)), yaux[0])
            # PAD to common polygon length
            if len(xaux_poly) < max_length_lines_poly:
                pad = max_length_lines_poly - len(xaux_poly)
                xaux_poly = np.concatenate([xaux_poly, np.full(pad, xaux_poly[-1])])
                yaux_poly = np.concatenate([yaux_poly, np.full(pad, yaux_poly[-1])])
            annot_x = data.delta_x if data.delta_x is not None else xaux_poly[0]
            annot_y = data.delta_y if data.delta_y is not None else yaux_poly[0]
            curves_dict[label] = {
                x_key: xaux_poly,
                y_key: yaux_poly,
                color_key: data.color,
                linewidth_key: data.linewidth,
                linestyle_key: data.linestyle,
                opacity_key: data.opacity,
                depth_key: data.depth,
                annotation_x_key: annot_x,
                annotation_y_key: annot_y,
                label_angle_key: data.label_angle,
                label_color_key: data.label_color,
                label_size_key: data.label_size,
            }
        elif category == "Curves":
            x_key = f"xCurve_{label}"
            y_key = f"yCurve_{label}"
            xaux = data.x_coord
            yaux = data.y_coord
            # Optional envelopes for min/max curves
            y_min_aux = data.y_min
            y_max_aux = data.y_max
            annot_x = data.delta_x if data.delta_x is not None else xaux[0]
            annot_y = data.delta_y if data.delta_y is not None else yaux[0]
            # Pad curves (and envelopes, if present) to equal length
            if len(xaux) < max_length_curves:
                padding = max_length_curves - len(xaux)
                xaux = np.concatenate([xaux, np.full(padding, xaux[-1])])
                yaux = np.concatenate([yaux, np.full(padding, yaux[-1])])
                if y_min_aux is not None and y_max_aux is not None:
                    y_min_aux = np.concatenate([y_min_aux, np.full(padding, y_min_aux[-1])])
                    y_max_aux = np.concatenate([y_max_aux, np.full(padding, y_max_aux[-1])])
            curves_dict[label] = {
                x_key: xaux,
                y_key: yaux,
                color_key: data.color,
                linewidth_key: data.linewidth,
                linestyle_key: data.linestyle,
                opacity_key: data.opacity,
                depth_key: data.depth,
                annotation_x_key: annot_x,
                annotation_y_key: annot_y,
                label_angle_key: data.label_angle,
                label_color_key: data.label_color,
                label_size_key: data.label_size,
            }
            # If we have a (min, med, max) envelope, store padded copies
            # for later plotting of a semi-transparent band.
            if y_min_aux is not None and y_max_aux is not None:
                y_min_key = f"yCurve_min_{label}"
                y_max_key = f"yCurve_max_{label}"
                curves_dict[label][y_min_key] = y_min_aux
                curves_dict[label][y_max_key] = y_max_aux
        elif category == "Areas":
            # Areas are shaded regions defined by two y arrays; the second
            # array extends to a very large value above the plot.
            x_key = f"x_{label}"
            y_key = f"y_{label}"
            y2_key = f"y2_{label}"
            xaux = data.x_coord
            yaux = data.y_coord
            y2aux = np.full_like(yaux, 1e10, dtype=float)
            # PAD to common area length
            if len(xaux) < max_length_areas:
                pad = max_length_areas - len(xaux)
                xaux  = np.concatenate([xaux,  np.full(pad, xaux[-1])])
                yaux  = np.concatenate([yaux,  np.full(pad, yaux[-1])])
                y2aux = np.concatenate([y2aux, np.full(pad, y2aux[-1])])
            annot_x = data.delta_x if data.delta_x is not None else xaux[0]
            annot_y = data.delta_y if data.delta_y is not None else yaux[0]
            curves_dict[label] = {
                x_key: xaux,
                y_key: yaux,
                y2_key: y2aux,
                color_key: data.color,
                linewidth_key: data.linewidth,
                linestyle_key: data.linestyle,
                opacity_key: data.opacity,
                depth_key: data.depth,
                annotation_x_key: annot_x,
                annotation_y_key: annot_y,
                label_angle_key: data.label_angle,
                label_color_key: data.label_color,
                label_size_key: data.label_size,
            }
        elif category == "SingleFreq":
            # Single frequency detectors are represented by a vertical segment
            # (from y to a large y2) and a marker at y.  Use the same keys
            # as areas but treat them differently in plotting.
            x_key = f"x_{label}"
            y_key = f"y_{label}"
            y2_key = f"y2_{label}"
            xaux = data.x_coord
            yaux = data.y_coord
            # Some single frequency detectors specify y2 in their y_coord
            # array; if so interpret the second column as y2.
            if len(yaux) > 1 and not np.isscalar(yaux[0]):
                # Leave arrays unchanged
                y2aux = yaux[1]
            else:
                y2aux = np.full_like(yaux, 1e10, dtype=float)
            # PAD to common single-freq length
            if len(xaux) < max_length_single:
                pad = max_length_single - len(xaux)
                xaux  = np.concatenate([xaux,  np.full(pad, xaux[-1])])
                yaux  = np.concatenate([yaux,  np.full(pad, yaux[-1])])
                y2aux = np.concatenate([y2aux, np.full(pad, y2aux[-1])])
            annot_x = data.delta_x if data.delta_x is not None else xaux[0]
            annot_y = data.delta_y if data.delta_y is not None else yaux[0]
            curves_dict[label] = {
                x_key: xaux,
                y_key: yaux,
                y2_key: y2aux,
                color_key: data.color,
                linewidth_key: data.linewidth,
                linestyle_key: data.linestyle,
                opacity_key: data.opacity,
                depth_key: data.depth,
                annotation_x_key: annot_x,
                annotation_y_key: annot_y,
                label_angle_key: data.label_angle,
                label_color_key: data.label_color,
                label_size_key: data.label_size,
            }
        else:
            # Unknown category – treat as a basic curve
            x_key = f"xCurve_{label}"
            y_key = f"yCurve_{label}"
            xaux = data.x_coord
            yaux = data.y_coord
            annot_x = data.delta_x if data.delta_x is not None else xaux[0]
            annot_y = data.delta_y if data.delta_y is not None else yaux[0]
            curves_dict[label] = {
                x_key: xaux,
                y_key: yaux,
                color_key: data.color,
                linewidth_key: data.linewidth,
                linestyle_key: data.linestyle,
                opacity_key: data.opacity,
                depth_key: data.depth,
                annotation_x_key: annot_x,
                annotation_y_key: annot_y,
                label_angle_key: data.label_angle,
                label_color_key: data.label_color,
                label_size_key: data.label_size,
            }
    return curves_dict


def add_curves_to_plot(
    fig,
    curves_dict: Dict[str, Dict[str, object]],
    physics_category_dict: Dict[str, List[str]],
    curve_category_dict: Dict[str, List[str]],
    plot_source_rectangles: ColumnDataSource,
    plot_source_curves: ColumnDataSource,
    plot_source_areas: ColumnDataSource,
    plot_source_lollipops: ColumnDataSource,
    annotation_source: ColumnDataSource,
) -> Tuple:
    """Draw all curves onto the Bokeh figure and create annotations.

    This function iterates over the prepared ``curves_dict`` and adds
    lines, areas or single frequency markers to ``fig`` using the
    appropriate data sources.  For each curve a :class:`LabelSet` is
    created and stored in ``annotation_source``.  By default all
    detector curves (excluding user supplied curves) are made visible
    so that the initial figure matches Fig. 1 of arXiv:2501.11723.  The
    visibility of user curves and annotations can be toggled via the
    front‑end checkboxes.

    Parameters
    ----------
    fig : bokeh.plotting.figure
        The figure on which to draw the curves.
    curves_dict : dict
        Dictionary mapping labels to data arrays and style parameters.
    physics_category_dict, curve_category_dict : dict
        Classification dictionaries used only for category lookup.
    plot_source_rectangles, plot_source_curves, plot_source_areas,
    plot_source_lollipops : ColumnDataSource
        Data sources for different plot element types.
    annotation_source : ColumnDataSource
        Data source used for label annotations.

    Returns
    -------
    tuple
        The updated figure and data sources.
    """
    # Determine which labels correspond to user curves.  Any label
    # beginning with "Your curve" is considered a user curve and is
    # hidden by default.
    def is_user_curve(label: str) -> bool:
        return label.startswith("Your curve")

    # Current axis ranges for aspect ratio calculations
    fmin = fig.x_range.start
    fmax = fig.x_range.end
    Shmin = fig.y_range.start
    Shmax = fig.y_range.end
    ratio = ((np.log10(Shmax) - np.log10(Shmin)) / (np.log10(fmax) - np.log10(fmin))) * (fig.width / fig.height)
    angle_factor = 0.9

    for label, data in curves_dict.items():
        # Determine categories
        curve_category = None
        for cat, labels in curve_category_dict.items():
            if label in labels:
                curve_category = cat
                break
        # Build keys
        color_key = f"color_{label}"
        linewidth_key = f"linewidth_{label}"
        linestyle_key = f"linestyle_{label}"
        opacity_key = f"opacity_{label}"
        depth_key = f"depth_{label}"
        annotation_x_key = f"annotation_x_{label}"
        annotation_y_key = f"annotation_y_{label}"
        label_text_key = f"annotation_text_{label}"
        label_angle_key = f"label_angle_{label}"
        label_color_key = f"label_color_{label}"
        label_size_key = f"label_size_{label}"

        # Retrieve annotation values and convert angle to account for aspect ratio
        orig_angle = data[label_angle_key]
        display_angle = np.arctan(angle_factor / ratio * np.tan(orig_angle))
        annotation_x = data[annotation_x_key]
        annotation_y = data[annotation_y_key]
        label_color = data[label_color_key]
        label_size = data[label_size_key]

        # Insert annotation data into annotation_source
        annotation_source.add([annotation_x], annotation_x_key)
        annotation_source.add([annotation_y], annotation_y_key)
        annotation_source.add([display_angle], label_angle_key)
        annotation_source.add([label], label_text_key)
        annotation_source.add([label_color], label_color_key)
        annotation_source.add([label_size], label_size_key)

        # Determine default visibility
        # we set all curves to invisible here; the selection of thec curves
        # to show initially is made in scripts.js
        visible_default = False

        # Plot according to category
        if curve_category == "Lines":
            x_key = f"x_{label}"
            y_key = f"y_{label}"
            plot_source_rectangles.add(data[x_key], x_key)
            plot_source_rectangles.add(data[y_key], y_key)
            fig.line(
                x=x_key,
                y=y_key,
                source=plot_source_rectangles,
                color=data[color_key],
                line_width=data[linewidth_key],
                line_dash=data[linestyle_key],
                line_alpha=data[opacity_key],
                level=data[depth_key],
                name=label,
                visible=visible_default,
            )
        elif curve_category == "Curves":
            x_key = f"xCurve_{label}"
            y_key = f"yCurve_{label}"
            plot_source_curves.add(data[x_key], x_key)
            plot_source_curves.add(data[y_key], y_key)

            # If this curve carries an uncertainty envelope (min/med/max),
            # add the corresponding columns to the data source and draw a
            # semi-transparent band before the median line.
            y_min_key = f"yCurve_min_{label}"
            y_max_key = f"yCurve_max_{label}"
            if y_min_key in data and y_max_key in data:
                plot_source_curves.add(data[y_min_key], y_min_key)
                plot_source_curves.add(data[y_max_key], y_max_key)
                fig.varea(
                    x=x_key,
                    y1=y_min_key,
                    y2=y_max_key,
                    source=plot_source_curves,
                    color=data[color_key],
                    alpha=data[opacity_key] * 0.3,
                    level=data[depth_key],
                    name=f"{label}_band",
                    visible=visible_default,
                )

            # Draw the central (median) curve as usual
            fig.line(
                x=x_key,
                y=y_key,
                source=plot_source_curves,
                color=data[color_key],
                line_width=data[linewidth_key],
                line_dash=data[linestyle_key],
                line_alpha=data[opacity_key],
                level=data[depth_key],
                name=label,
                visible=visible_default,
            )
#        elif curve_category == "Curves":
#            x_key = f"xCurve_{label}"
#            y_key = f"yCurve_{label}"
#            plot_source_curves.add(data[x_key], x_key)
#            plot_source_curves.add(data[y_key], y_key)
#            fig.line(
#                x=x_key,
#                y=y_key,
#                source=plot_source_curves,
#                color=data[color_key],
#                line_width=data[linewidth_key],
#                line_dash=data[linestyle_key],
#                line_alpha=data[opacity_key],
#                level=data[depth_key],
#                name=label,
#                visible=visible_default,
#            )
        elif curve_category == "Areas":
            x_key = f"x_{label}"
            y_key = f"y_{label}"
            y2_key = f"y2_{label}"
            plot_source_areas.add(data[x_key], x_key)
            plot_source_areas.add(data[y_key], y_key)
            plot_source_areas.add(data[y2_key], y2_key)
            fig.varea(
                x=x_key,
                y1=y_key,
                y2=y2_key,
                source=plot_source_areas,
                color=data[color_key],
                alpha=data[opacity_key],
                level=data[depth_key],
                name=label,
                visible=visible_default,
            )
        elif curve_category == "SingleFreq":
            x_key = f"x_{label}"
            y_key = f"y_{label}"
            y2_key = f"y2_{label}"
            plot_source_lollipops.add(data[x_key], x_key)
            plot_source_lollipops.add(data[y_key], y_key)
            plot_source_lollipops.add(data[y2_key], y2_key)
            # Draw the vertical segment
            fig.segment(
                x0=x_key,
                y0=y_key,
                x1=x_key,
                y1=y2_key,
                source=plot_source_lollipops,
                color=data[color_key],
                line_width=data[linewidth_key],
                line_dash=data[linestyle_key],
                alpha=data[opacity_key],
                level=data[depth_key],
                name=label,
                visible=visible_default,
            )
            # Draw the marker
            fig.scatter(
                x=x_key,
                y=y_key,
                source=plot_source_lollipops,
                size=5,
                color=data[color_key],
                fill_alpha=data[opacity_key],
                level=data[depth_key],
                name=f"lollipop_{label}",
                visible=visible_default,
            )
        else:
            # Unknown category – treat as a simple line
            x_key = f"xCurve_{label}"
            y_key = f"yCurve_{label}"
            plot_source_curves.add(data[x_key], x_key)
            plot_source_curves.add(data[y_key], y_key)
            fig.line(
                x=x_key,
                y=y_key,
                source=plot_source_curves,
                color=data[color_key],
                line_width=data[linewidth_key],
                line_dash=data[linestyle_key],
                line_alpha=data[opacity_key],
                level=data[depth_key],
                name=label,
                visible=visible_default,
            )
        # Add the annotation as a LabelSet; initially hidden to avoid clutter
        annotation = LabelSet(
            x=annotation_x_key,
            y=annotation_y_key,
            text=label_text_key,
            x_offset=0,
            y_offset=0,
            source=annotation_source,
            text_font_size=label_size_key,
            text_color=label_color_key,
            angle=label_angle_key,
            visible=visible_default,
            name=f"annotation_{label}",
        )
        fig.add_layout(annotation)
    return (
        fig,
        plot_source_rectangles,
        plot_source_curves,
        plot_source_areas,
        plot_source_lollipops,
        annotation_source,
    )
