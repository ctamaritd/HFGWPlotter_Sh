#HGSapp.py

# Import all the relevant libraries and packages

from aux.imports import *

from aux.data_files import detector_data
from aux.aux_functions import load_and_categorize_data
from aux.aux_functions import create_sliders
from aux.aux_functions import create_curves_dict
from aux.aux_functions import add_curves_to_plot

# Create a Blueprint
Shplot = Blueprint('Shplot', __name__, static_folder='Shplot/static', template_folder='Shplot/templates')

# Suppress specific Bokeh warning
warnings.filterwarnings("ignore", message="ColumnDataSource's columns must be of the same length")

# Create a Flask app and register the Blueprint with a URL prefix
app = Flask(__name__)
app.secret_key = 'NotSoSecretKey'
UPLOAD_FOLDER = '/tmp/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

## Load detector curves

# Load data into Data class instances collected in the dictionary data_instances
# Create a dictionary category_dict containing the experiment labels divided into categories (Indirect bounds, 
# Direct bounds, Projected bounds and others)
data_instances, physics_category_dict, curve_category_dict = load_and_categorize_data(detector_data)
## Define app section

@Shplot.before_request
def assign_user_id():
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())

@app.route('/about')
def about():
    return render_template('about.html')

# @app.route('/favicon.ico')
# def favicon():
#     return send_from_directory(os.path.join(app.root_path, 'static'),
#                                'favicon.ico', mimetype='image/vnd.microsoft.icon')

@Shplot.route('/get_comments')
def get_comments():
    label = request.args.get('label')
    data_instance = data_instances.get(label, None)
    comment = data_instance.comment if data_instance and data_instance.comment not in [None, ''] else None

    return jsonify({'comment': comment})

@Shplot.route('/upload', methods=['POST'])
def upload():
    """
    Handle uploads of user‑defined curves.  The client should provide the uploaded CSV
    file under the key ``csvfile`` and may optionally include a ``curve_index``
    field to select which user curve slot to populate.  If no index is provided
    the first slot (1) is used.  Uploaded files are stored on disk under a
    session‑specific name so that multiple curves can be uploaded in a single
    session.  All files must have ``.csv`` suffix.
    """
    # Determine which curve index we are saving to.  Default to "1".
    index = request.form.get('curve_index', '1')
    file = request.files.get('csvfile')
    # Only save if the file name looks like a CSV
    if file and file.filename.endswith('.csv'):
        user_id = session.get("user_id")
        # Store multiple files per session using the index in the filename
        path = os.path.join(UPLOAD_FOLDER, f"{user_id}_{index}.csv")
        file.save(path)
    return '', 204  # No Content; prevents browser refresh

# Flask route to serve the HTML template with the initial Bokeh plot
@Shplot.route('/')
def index():
    session_id = session.get("user_id")
    script_bokeh_plot = server_document(url=f"http://localhost:5006/Shplotworkers/plot", arguments={"session_id": 
    session_id})

    return render_template(
        'index.html',
        script_bokeh_plot = script_bokeh_plot,
        bokeh_css=INLINE.render_css(),
        bokeh_js=INLINE.render_js(),
        physics_category_dict= physics_category_dict,
        curve_category_dict= curve_category_dict
    )

#Bokeh app for all
def bokeh_plot_app(doc):
    args = doc.session_context.request.arguments
    session_id = args.get("session_id", [b"default"])[0].decode()
    # Each uploaded user curve will be stored with a suffix indicating its index.  We
    # initialise a list of CSV file paths for this session.  A single file
    # without a suffix is kept for backwards compatibility.
    csv_files = []
    # Precompute the file names for up to three user curves.  More curves can be
    # added by extending this range.  Files that do not exist will simply be
    # ignored when loading.
    for idx in range(1, 4):
        csv_files.append(os.path.join(UPLOAD_FOLDER, f"{session_id}_{idx}.csv"))
    # Backwards compatible single file
    csv_files.append(os.path.join(UPLOAD_FOLDER, f"{session_id}.csv"))
    last_modified = {fname: None for fname in csv_files}

    # Global ColumnDataSource objects to manage plot data
    plot_source_rectangles = ColumnDataSource(data=dict(), name='plot_source_rectangles')
    plot_source_curves = ColumnDataSource(data=dict(), name='plot_source_curves')
    plot_source_areas = ColumnDataSource(data=dict(), name='plot_source_areas')
    plot_source_lollipops = ColumnDataSource(data=dict(), name='plot_source_lollipops')
    annotation_source = ColumnDataSource(data=dict(), name='annotation_source')

    # Set up the figure using the Fig. 1 default ranges.  These limits are
    # chosen to match Fig. 1 of arXiv:2501.11723.
    Shmin = 10**-25.5
    Shmax = 10**-15.5
    fmin = 1e1
    fmax = 1e11

    plot_width = int(900)
    plot_height = 600
    xrange = (fmin, fmax)
    yrange = (Shmin, Shmax)

    fig = figure(background_fill_color='white',
    border_fill_color='black',
    border_fill_alpha=0.0,
    height= plot_height,
    width= plot_width,
    x_axis_label=r'GW frequency $$f\,\,[{\rm Hz}]$$',
    x_axis_type='log',
    x_axis_location='below',
    x_range=xrange,
    y_axis_label=r'noise-equivalent strain PSD $$\left(S_h^{\rm noise}\right)^{1/2} [{\rm Hz}^{-1/2}]$$',
    y_axis_type='log',
    y_axis_location='left',
    y_range=yrange,
    toolbar_location='below',
    tools='save', name = 'myplot')
    fig.xgrid.level = 'image'
    fig.ygrid.level = 'image'
    # Extra logarithmic axes on top and right
    log_axis_top = LogAxis()
    fig.add_layout(log_axis_top, 'above')
    log_axis_right = LogAxis()
    fig.add_layout(log_axis_right, 'right')
    # Custom tick locations
    custom_ticks_xaxis= [10.**i for i in range(-19,21)]
    custom_ticks_yaxis= [10.**i for i in range(-40,1)]
    custom_ticks_minor_xaxis = [j * 10.**i for i in range(-19, 21) for j in range(2,10)]
    custom_ticks_minor_yaxis = [j * 10.**i for i in range(-41, 1) for j in range(2,10)]
    fig.xaxis.ticker = FixedTicker(ticks=custom_ticks_xaxis, minor_ticks=custom_ticks_minor_xaxis)
    fig.yaxis.ticker = FixedTicker(ticks=custom_ticks_yaxis, minor_ticks=custom_ticks_minor_yaxis)
    # Adjust axis label sizes
    fig.xaxis.major_label_text_font_size = "12pt"
    fig.yaxis.major_label_text_font_size = "12pt"
    fig.xaxis.axis_label_text_font_size = "12pt"
    fig.yaxis.axis_label_text_font_size = "12pt"
    # Logo in the bottom right corner
    logo_source = ColumnDataSource(dict(url=["/Shplot/static/logo.png"], x=[6.e10], y=[5e-26]))
    fig.add_glyph(logo_source, ImageURL(url="url", x="x", y="y", w=160, h=52.247,
    w_units='screen', h_units='screen', anchor='bottom_right', global_alpha=0.7))

    # Set up sliders and user controls.  Extended to include a line style
    # selector for user curves.  The create_sliders helper will now return
    # an additional widget for selecting the line style.
    slider_x, slider_y, slider_width, slider_height, user_color_picker, user_line_style_selector, user_label_input, user_label_size, user_label_x, user_label_y, user_label_angle = create_sliders(fig, Shmin, Shmax)

    # Create dictionary of curves
    curves_dict = create_curves_dict(data_instances, physics_category_dict, curve_category_dict)

    # Link curves to the chart.
    fig, plot_source_rectangles, plot_source_curves, plot_source_areas, plot_source_lollipops, annotation_source = \
        add_curves_to_plot(
            fig,
            curves_dict,
            physics_category_dict,
            curve_category_dict,
            plot_source_rectangles,
            plot_source_curves,
            plot_source_areas,
            plot_source_lollipops,
            annotation_source,
        )

#    # After adding curves, set all non‑user curves visible so that the
#    # initial figure matches Fig. 1.  The checkboxes still control
#    # visibility toggles via the front‑end.
#    for renderer in fig.renderers:
#        # Only lines, areas and segments carry a name we can match.  Skip
#        # glyphs without a name or user curve glyphs.  Lollipop glyphs
#        # representing single frequency points use the "lollipop_" prefix.
#        name = getattr(renderer, 'name', None)
#        if name and not name.startswith('Your curve') and not name.startswith('lollipop_'):
#            renderer.visible = True
#    # Legend entries are created on demand below; they do not affect visibility.

    # Build a small legend highlighting the meaning of curve colours and styles.
    renderer_current = fig.select(name="LIGO")
    renderer_ongoing = fig.select(name="DMRadio-GUT")
    renderer_ongoing_res = fig.select(name="DMRadio-GUT-res")
    renderer_proposed =  fig.select(name="Mag. Weber bars")
    renderer_proposed_res =  fig.select(name="Mag. Weber bars (res)")
    dummy_line = fig.line([], [], line_alpha=0)  # Invisible line for the "header"
    legend = Legend(items=[
        (r"Current", [renderer_current[0]]),
        (r"In development (solid: broad, dotted: res.)", [renderer_ongoing[0],renderer_ongoing_res[0]]),
        (r"Proposed (solid: broad, dotted: res.)", [renderer_proposed[0],renderer_proposed_res[0]]),
    ],
    glyph_height=20,
    glyph_width=20,
    spacing=-1,
    padding=100)
    legend.label_text_font_size = "11pt"
    legend.location = (10, 10)
    legend.border_line_color = None
    legend.background_fill_alpha = 0.5
    fig.add_layout(legend, 'center')

    # Layout containers for plot and controls.  Additional user curve controls
    # will be appended later when files are uploaded.
    layout_container = column(fig)
    layout_size = column(Div(text="<h1>Plot range and size</h1>"), slider_x, slider_y, slider_width, slider_height)
    # Start with an empty list of user panels; one will be added for each curve
    user_panels = []

    # Callback to recompute annotation angles when ranges change
    def update_annotation_angles(curves_dict,  annotation_source, fig, fmin, fmax, Shmin, Shmax):
        nonlocal user_label_angle
        new_data_annotation = dict(annotation_source.data)
        curves_dict_to_use = curves_dict
        for label, data in curves_dict_to_use.items():
            annotation_x_key = f'annotation_x_{label}'
            annotation_y_key = f'annotation_y_{label}'
            label_angle_key  = f'label_angle_{label}'
            x_label = data.get(annotation_x_key, 0)
            y_label = data.get(annotation_y_key, 0)
            new_data_annotation[annotation_x_key] = [x_label]
            new_data_annotation[annotation_y_key] = [y_label]
            label_angle = data.get(label_angle_key, 0)
            ratio = ((np.log10(Shmax)-np.log10(Shmin))/(np.log10(fmax)-np.log10(fmin)))*fig.width/(fig.height-0)
            new_label_angle = np.arctan(1/ratio*(np.tan(label_angle)))
            new_data_annotation[label_angle_key] = [new_label_angle]
            # If updating the primary user curve, reflect the new angle in the slider
            if label == 'Your curve':
                user_label_angle.value = new_label_angle
        return new_data_annotation

    # Update callbacks for sliders
    def update_frange(new, curves_dict):
        nonlocal fig, annotation_source, logo_source, fmin, fmax
        fmin = 10.**new[0]; fmax = 10.**new[1]
        fig.x_range.start  = fmin; fig.x_range.end = fmax
        logo_source.data['x'] = [10**(new[1]-(new[1]-new[0])/49.5833)]
        annotation_source.data = update_annotation_angles(curves_dict, annotation_source, fig, fmin, fmax, Shmin, Shmax)
    slider_x.on_change('value', lambda attr, old, new: update_frange(new, curves_dict))

    def update_Shrange(new, curves_dict):
        nonlocal fig, annotation_source, logo_source, Shmin, Shmax
        Shmin = 10.**new[0]; Shmax = 10.**new[1]
        fig.y_range.start = Shmin; fig.y_range.end = Shmax
        logo_source.data['y'] = [10**(new[0]+(new[1]-new[0])/45.0758)]
        annotation_source.data =  update_annotation_angles(curves_dict, annotation_source, fig, fmin, fmax, Shmin, Shmax)
    slider_y.on_change('value', lambda attr, old, new: update_Shrange(new, curves_dict))

    def update_width(new, curves_dict):
        nonlocal fig, annotation_source
        fig.width = slider_width.value
        annotation_source.data =  update_annotation_angles(curves_dict,  annotation_source, fig, fmin, fmax, Shmin, Shmax)
    slider_width.on_change('value', lambda attr, old, new: update_width(new, curves_dict))

    def update_height(new, curves_dict):
        nonlocal fig, annotation_source
        fig.height = slider_height.value
        annotation_source.data =  update_annotation_angles(curves_dict,  annotation_source, fig, fmin, fmax, Shmin, Shmax)
    slider_height.on_change('value',  lambda attr, old, new: update_height(new, curves_dict))

    # User curve update callbacks.  A dictionary keyed by curve label will be
    # populated when user curves are added.  Each entry contains the
    # corresponding callback functions.
    user_update_callbacks = {}

    # Called when a user selects a new colour for a curve
    # Called when a user chooses a different colour
    def make_user_color_callback(label):
        def cb(attr, old, new):
            nonlocal annotation_source

            # Update the main line colour
            line_renderers = fig.select(name=label)
            if line_renderers:
                line = line_renderers[0]
                line.glyph.line_color = new

            # If there is an uncertainty band for this curve, update its colour too
            band_name = f"{label}_band"
            band_renderers = fig.select(name=band_name)
            if band_renderers:
                band = band_renderers[0]
                # varea uses fill_color for the band
                band.glyph.fill_color = new

            # Update the annotation (label) colour stored in annotation_source
            new_data_annotation = dict(annotation_source.data)
            label_color_key = f"label_color_{label}"
            new_data_annotation[label_color_key] = [new]
            annotation_source.data = new_data_annotation

        return cb

    # Called when a user chooses a different line style
    def make_user_style_callback(label):
        def cb(attr, old, new):
            line = fig.select(name=label)[0]
            # Map selection index to Bokeh dash pattern
            options = {0:'solid', 1:'dashed', 2:'dotted', 3:'dotdash'}
            line.glyph.line_dash = options.get(new, 'solid')
        return cb

    # Called when a user changes the custom label text
    def make_user_label_callback(label):
        def cb(attr, old, new):
            nonlocal annotation_source
            new_data_annotation = dict(annotation_source.data)
            label_text_key = f'annotation_text_{label}'
            new_data_annotation[label_text_key] = [new]
            annotation_source.data = new_data_annotation
        return cb

    # Called when a user adjusts the label size
    def make_user_label_size_callback(label):
        def cb(attr, old, new):
            nonlocal annotation_source
            new_data_annotation = dict(annotation_source.data)
            label_size_key = f'label_size_{label}'
            new_data_annotation[label_size_key] = [new]
            annotation_source.data = new_data_annotation
        return cb

    # Called when a user moves the label horizontally
    def make_user_label_x_callback(label):
        def cb(attr, old, new):
            nonlocal annotation_source, curves_dict
            annotation_x_key = f'annotation_x_{label}'
            print(label, annotation_x_key) # FIXME
            curves_dict[label][annotation_x_key] = 10.**new
            new_data_annotation = dict(annotation_source.data)
            new_data_annotation[annotation_x_key] = [10.**new]
            annotation_source.data = new_data_annotation
        return cb

    # Called when a user moves the label vertically
    def make_user_label_y_callback(label):
        def cb(attr, old, new):
            nonlocal annotation_source, curves_dict
            annotation_y_key = f'annotation_y_{label}'
            annotation_y_aux = 10.**new
            curves_dict[label][annotation_y_key] = annotation_y_aux
            new_data_annotation = dict(annotation_source.data)
            new_data_annotation[annotation_y_key] = [10.**new]
            annotation_source.data = new_data_annotation
        return cb

    # Called when a user rotates the label
    def make_user_label_angle_callback(label):
        def cb(attr, old, new):
            nonlocal annotation_source, curves_dict, fmin, fmax, Shmin, Shmax
            label_angle_key  = f'label_angle_{label}'
            new_data_annotation = dict(annotation_source.data)
            new_data_annotation[label_angle_key] = [new]
            ratio = ((np.log10(Shmax)-np.log10(Shmin))/(np.log10(fmax)-np.log10(fmin)))*fig.width/(fig.height-0)
            new_label_angle_dict = np.arctan(1/ratio*(np.tan(new)))
            curves_dict[label][label_angle_key] = new_label_angle_dict
            annotation_source.data = new_data_annotation
        return cb

    # Function to create user controls for a given user curve label.  Returns
    # a layout containing the controls and registers callbacks.
    def create_user_panel(label):
        # Each panel contains colour picker, line style selector and basic annotation controls
        color_picker = ColorPicker(
            title=f"Colour for {label}",
            color="darkred",
            name=f"color_{label}",
        )
        # The final option corresponds to the ``dotdash`` pattern understood by Bokeh.
        style_selector = RadioButtonGroup(
            labels=["solid", "dashed", "dotted", "dotdash"],
            active=0,
            name=f"style_{label}",
        )
        label_input = TextInput(
            title=f"Label for {label}",
            value=label,
            name=f"label_text_{label}",
        )
        label_size_input = TextInput(
            title=f"Label size for {label}",
            value="9pt",
            name=f"label_size_{label}",
        )
        label_x = Slider(
            title=f"x coord for {label}",
            start=-18.0,
            end=20.0,
            step=0.1,
            value=-18.0,
            format=CustomJSTickFormatter(
                code="return ((Math.pow(10,tick)).toExponential(0))"
            ),
            name=f"label_x_{label}",
        )
        label_y = Slider(
            title=f"y coord for {label}",
            start=-42.0,
            end=-12.0,
            step=0.1,
            value=-30.0,
            format=CustomJSTickFormatter(
                code="return ((Math.pow(10,tick)).toExponential(0))"
            ),
            name=f"label_y_{label}",
        )
        label_angle_slider = Slider(
            title=f"angle for {label}",
            start=-np.pi,
            end=np.pi,
            step=0.01,
            value=0.0,
            format=CustomJSTickFormatter(
                code='return (tick * 180 / Math.PI).toFixed(0) + "°";'
            ),
            name=f"label_angle_{label}",
        )

        # Register callbacks (unchanged)
        color_picker.on_change("color", make_user_color_callback(label))
        style_selector.on_change("active", make_user_style_callback(label))
        label_input.on_change("value", make_user_label_callback(label))
        label_size_input.on_change("value", make_user_label_size_callback(label))
        label_x.on_change("value", make_user_label_x_callback(label))
        label_y.on_change("value", make_user_label_y_callback(label))
        label_angle_slider.on_change("value", make_user_label_angle_callback(label))

        panel = column(
            Div(text=f"<h1>Customize {label}</h1>"),
            color_picker,
            style_selector,
            label_input,
            label_size_input,
            label_x,
            label_y,
            label_angle_slider,
            visible=False,
            name=f"panel2_{label}",
        )
        return panel

    # Create user panels for up to three user curves
    for i in range(1, 4):
        lbl = f"Your curve {i}" if i > 1 else "Your curve"
        user_panels.append(create_user_panel(lbl))

    # Periodic callback to load external CSVs for user curves.  Each CSV file
    # populates a separate entry in the curves_dict and plot sources.  When
    # a file is longer than the current maximum length, the other curves are
    # padded so that array lengths match.
    def update_from_external_csv():
        nonlocal plot_source_curves, curves_dict, last_modified, fig
        updated = False

        for idx, path in enumerate(csv_files):
            if not os.path.exists(path):
                continue

            stat = os.stat(path)
            if last_modified[path] is not None and stat.st_mtime <= last_modified[path]:
                continue

            last_modified[path] = stat.st_mtime
            updated = True

            try:
                # Read CSV without assuming number of columns
                df = pd.read_csv(path, header=None)
                ncols = df.shape[1]

                if ncols >= 4:
                    # New format: x, y_min, y_med, y_max
                    df = df.iloc[:, :4]
                    df.columns = ["x", "y_min", "y_med", "y_max"]
                    has_envelope = True
                elif ncols >= 2:
                    # Old format: x, y
                    df = df.iloc[:, :2]
                    df.columns = ["x", "y"]
                    has_envelope = False
                else:
                    print(f"CSV {path} has too few columns (n={ncols}), ignoring.")
                    continue

                xuser = df["x"].to_numpy()
                lenCSV = len(xuser)

                if has_envelope:
                    y_med = df["y_med"].to_numpy()
                    y_min = df["y_min"].to_numpy()
                    y_max = df["y_max"].to_numpy()
                else:
                    y_med = df[df.columns[-1]].to_numpy()
                    y_min = None
                    y_max = None

                # This is the label used in curves_dict and in the figure
                label = f"Your curve {idx+1}" if idx > 0 else "Your curve"

                x_key = f"xCurve_{label}"
                y_key = f"yCurve_{label}"
                y_min_key = f"yCurve_min_{label}"
                y_max_key = f"yCurve_max_{label}"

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

                # Ensure an entry exists in curves_dict for this label
                if label not in curves_dict:
                    # Initialise with basic visual properties for the user curve
                    curves_dict[label] = {
                        x_key: xuser,
                        y_key: y_med,
                        color_key: "darkred",
                        linewidth_key: 3,
                        linestyle_key: "solid",
                        opacity_key: 1.0,
                        depth_key: "glyph",
                        annotation_x_key: xuser[0] if lenCSV else 0,
                        annotation_y_key: y_med[0] if lenCSV else 0,
                        label_angle_key: 0.0,
                        label_color_key: "darkred",
                        label_size_key: "9pt",
                    }
                    # If the uploaded file has an envelope, store it as well
                    if has_envelope:
                        curves_dict[label][y_min_key] = y_min
                        curves_dict[label][y_max_key] = y_max

                lenDict = len(curves_dict[label][x_key]) if x_key in curves_dict[label] else 0

                # ------------------------------------------------------------------
                # Case 1: CSV length <= current max length -> pad uploaded curve
                # ------------------------------------------------------------------
                if lenDict >= lenCSV:
                    nextra = lenDict - lenCSV
                    if nextra > 0:
                        xextra = np.full(nextra, xuser[-1])
                        yextra = np.full(nextra, y_med[-1])
                        xuser = np.concatenate([xuser, xextra])
                        y_med = np.concatenate([y_med, yextra])
                        if has_envelope:
                            y_min_extra = np.full(nextra, y_min[-1])
                            y_max_extra = np.full(nextra, y_max[-1])
                            y_min = np.concatenate([y_min, y_min_extra])
                            y_max = np.concatenate([y_max, y_max_extra])

                    curves_dict[label][x_key] = xuser
                    curves_dict[label][y_key] = y_med
                    plot_source_curves.data[x_key] = xuser
                    plot_source_curves.data[y_key] = y_med

                    if has_envelope:
                        curves_dict[label][y_min_key] = y_min
                        curves_dict[label][y_max_key] = y_max
                        plot_source_curves.data[y_min_key] = y_min
                        plot_source_curves.data[y_max_key] = y_max

                # ------------------------------------------------------------------
                # Case 2: CSV length > current max length -> extend all Curves
                # ------------------------------------------------------------------
                else:
                    new_data_curves = {}
                    nextra = lenCSV - lenDict

                    for lbl, data in curves_dict.items():
                        # Determine the category of the curve
                        category = None
                        for cat, labels in curve_category_dict.items():
                            if lbl in labels:
                                category = cat
                                break

                        if category == "Curves":
                            x_key_lbl = f"xCurve_{lbl}"
                            y_key_lbl = f"yCurve_{lbl}"
                            y_min_key_lbl = f"yCurve_min_{lbl}"
                            y_max_key_lbl = f"yCurve_max_{lbl}"

                            if "Your curve" not in lbl:
                                # Extend non-user curves
                                xaux = data[x_key_lbl]
                                yaux = data[y_key_lbl]
                                xextra = np.full(nextra, xaux[lenDict - 1])
                                yextra = np.full(nextra, yaux[lenDict - 1])
                                xaux = np.concatenate([xaux, xextra])
                                yaux = np.concatenate([yaux, yextra])
                                curves_dict[lbl][x_key_lbl] = xaux
                                curves_dict[lbl][y_key_lbl] = yaux
                                new_data_curves[x_key_lbl] = xaux
                                new_data_curves[y_key_lbl] = yaux

                                # If this curve has an envelope, extend it too
                                if y_min_key_lbl in data and y_max_key_lbl in data:
                                    y_min_aux = data[y_min_key_lbl]
                                    y_max_aux = data[y_max_key_lbl]
                                    y_min_extra = np.full(nextra, y_min_aux[lenDict - 1])
                                    y_max_extra = np.full(nextra, y_max_aux[lenDict - 1])
                                    y_min_aux = np.concatenate([y_min_aux, y_min_extra])
                                    y_max_aux = np.concatenate([y_max_aux, y_max_extra])
                                    curves_dict[lbl][y_min_key_lbl] = y_min_aux
                                    curves_dict[lbl][y_max_key_lbl] = y_max_aux
                                    new_data_curves[y_min_key_lbl] = y_min_aux
                                    new_data_curves[y_max_key_lbl] = y_max_aux

                            # For the current user curve, store the uploaded data
                            if lbl == label:
                                curves_dict[lbl][x_key] = xuser
                                curves_dict[lbl][y_key] = y_med
                                new_data_curves[x_key] = xuser
                                new_data_curves[y_key] = y_med
                                if has_envelope:
                                    curves_dict[lbl][y_min_key] = y_min
                                    curves_dict[lbl][y_max_key] = y_max
                                    new_data_curves[y_min_key] = y_min
                                    new_data_curves[y_max_key] = y_max

                    plot_source_curves.data = new_data_curves

                # ------------------------------------------------------------------
                # Create or toggle the band glyph for this user curve
                # ------------------------------------------------------------------
                band_name = f"{label}_band"
                band_renderers = fig.select(name=band_name)
                # check line visibility to determine band visibility
                line_renderers = fig.select(name=label)
                line_visible = bool(line_renderers and line_renderers[0].visible)
                if has_envelope:
                    # Ensure we have CDS columns for the band
                    if y_min_key not in plot_source_curves.data:
                        plot_source_curves.data[y_min_key] = curves_dict[label][y_min_key]
                    if y_max_key not in plot_source_curves.data:
                        plot_source_curves.data[y_max_key] = curves_dict[label][y_max_key]

                    # Create the varea glyph if it doesn't exist yet
                    if not band_renderers:
                        fig.varea(
                            x=x_key,
                            y1=y_min_key,
                            y2=y_max_key,
                            source=plot_source_curves,
                            color=curves_dict[label][color_key],
                            alpha=curves_dict[label][opacity_key] * 0.3,
                            level=curves_dict[label][depth_key],
                            name=band_name,
                            visible=line_visible,
                        )
                    else:
                        # Just make sure it's still invisible if it already exists
                        band_renderers[0].visible = line_visible
                else:
                    # No envelope in this upload: hide the band if it exists
                    if band_renderers:
                        band_renderers[0].visible = False

                print(f"CSV loaded for session {session_id}: {path}")

            except Exception as e:
                print(f"Error reading CSV {path}: {e}")
        # If 'updated' is False, there is nothing to do this cycle

    # periodically check for updated curve data
    doc.add_periodic_callback(update_from_external_csv, 2000)

    # Clean up uploaded files when session ends
    def cleanup_session(session_context):
        try:
            for path in csv_files:
                if os.path.exists(path):
                    os.remove(path)
        except Exception as e:
            print(f"[ERROR] Failed to delete files for session {session_id}: {e}")
    doc.on_session_destroyed(cleanup_session)

    # Compose final layout: plot, spacing lines, size controls and user panels
    # Add vertical separators between columns for clarity
    separator_h = Div(text="<div style='height: 10px; background-color: black; width: 100%;'></div>")
    separator_v1 = Div(text="<div style='width: 10px; background-color: black; height: 100%;'></div>")
    separator_v2 = Div(text="<div style='width: 10px; background-color: black; height: 100%;'></div>")
    final_layout = column(
        layout_container,
        separator_h,
        row(layout_size, separator_v1, separator_v2, *user_panels),
        sizing_mode="scale_both"
    )
    doc.add_root(final_layout)

plot_app = Application(FunctionHandler(bokeh_plot_app))
app.register_blueprint(Shplot, url_prefix='/Shplot')

###########################################
##CODE TO RUN WITH FLASK INTEGRATED SERVER
###########################################
# Start Flask app in a separate thread
flask_thread = Thread(target=lambda: app.run(debug=True, port=5003, use_reloader=False))
flask_thread.start()
# Create and start a single Bokeh server with the different apps with different urls
server = Server({'/plot': plot_app}, prefix="/Shplotworkers", io_loop=IOLoop.current(), allow_websocket_origin=["*","localhost:5006","127.0.0.1:5006","localhost:5003","127.0.0.1:5003"], port=5006)
server.start()
if __name__ == '__main__':
     server.io_loop.start()
