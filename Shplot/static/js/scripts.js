// static/js/scripts.js

/*
 * Front‑end logic for the high frequency gravitational wave plotter.
 *
 * This script extends the original behaviour to support multiple user curves
 * and to persist user settings (selected curves and slider ranges) across
 * sessions using the browser's localStorage.  Each upload form has a
 * ``data‑curve‑index`` attribute indicating which user curve slot it
 * corresponds to.  When a file is submitted the index is sent to the
 * backend so that the appropriate curve is updated.  A button allows the
 * user to reveal additional upload slots up to the predefined maximum.
 */

const USER_CURVE_LABELS = ["Your curve", "Your curve 2", "Your curve 3"];
const STORAGE_KEY = "hfgw_state";

//function updatePlot(button_label) {
//    console.log(button_label);
//
//    const checkbox = document.getElementById(button_label);
//    const isChecked = checkbox && checkbox.checked;
//
//    const glyph = Bokeh.documents[0].get_model_by_name(button_label);
//    if (glyph) {
//        glyph.visible = isChecked;
//    }
//    const glyph2 = Bokeh.documents[0].get_model_by_name(`lollipop_${button_label}`);
//    if (glyph2) {
//        glyph2.visible = isChecked;
//    }
//    const glyph3 = Bokeh.documents[0].get_model_by_name(`panel2_${button_label}`);
//    if (glyph3) {
//        glyph3.visible = isChecked;
//    }
//    const annotation = Bokeh.documents[0].get_model_by_name(`annotation_${button_label}`);
//    if (annotation) {
//        annotation.visible = !annotation.visible;
//    }
//    // Persist state whenever a checkbox changes
//    saveState();
//}

function updatePlot(button_label) {
    console.log(button_label);

    const checkbox = document.getElementById(button_label);
    const isChecked = checkbox && checkbox.checked;

    // If Bokeh is not yet ready, just persist the checkbox state.
    // This avoids exceptions during restoreState().
    if (typeof Bokeh === 'undefined' ||
        !Bokeh.documents ||
        Bokeh.documents.length === 0) {
        saveState();
        return;
    }

    const doc = Bokeh.documents[0];

    const glyph = doc.get_model_by_name(button_label);
    if (glyph) {
        glyph.visible = isChecked;
    }
    const glyph2 = doc.get_model_by_name(`lollipop_${button_label}`);
    if (glyph2) {
        glyph2.visible = isChecked;
    }
    const glyph3 = doc.get_model_by_name(`panel2_${button_label}`);
    if (glyph3) {
        glyph3.visible = isChecked;
    }
    const annotation = doc.get_model_by_name(`annotation_${button_label}`);
    if (annotation) {
        annotation.visible = !annotation.visible;
    }
    const band = doc.get_model_by_name(`${button_label}_band`);
    if (band) {
        band.visible = isChecked;
    }
    // Persist state whenever a checkbox changes
    saveState();
}



var checkedCurves = {}; // Object to store label and comment

function updateComments(checkboxElement) {
    const label = checkboxElement.value;
    const isChecked = checkboxElement.checked;
    const commentsBox = document.getElementById('comments-box');

    console.log("Checkbox clicked:", label, "Checked:", isChecked);

    if (isChecked) {
        console.log("Fetching comments for:", label);
        fetch(`/Shplot/get_comments?label=${label}`)
            .then(response => response.json())
            .then(data => {
                console.log("Data received for:", label, "Comment:", data.comment);
                if (data.comment) {
                    checkedCurves[label] = data.comment;
                } else {
                    delete checkedCurves[label];
                }
                displayComments();
            })
            .catch(error => {
                console.error('Error fetching comments for:', label, error);
                delete checkedCurves[label];
                displayComments();
            });
    } else {
        delete checkedCurves[label];
        displayComments();
    }
}

function displayComments() {
    const commentsBox = document.getElementById('comments-box');
    const allCommentsHtml = Object.entries(checkedCurves)
        .filter(([label, comment]) => comment && comment.trim() !== '')
        .map(([label, comment]) => '<strong>' + label + ':</strong> ' + comment)
        .join('<br><br>');
    commentsBox.innerHTML = allCommentsHtml;
}

/**
 * Save the current UI state into localStorage.  The stored properties
 * include the state of all checkboxes and the values of the range
 * and size sliders.  The Bokeh models are identified by name (assigned
 * in the Python code).
 */
function saveState() {
    try {
        const state = {};

        // Save checkbox states (includes user-curve checkboxes)
        state.checked = [];
        document
            .querySelectorAll(".form-check-input[type='checkbox']")
            .forEach((cb) => {
                state.checked.push({ id: cb.id, checked: cb.checked });
            });

        // Save slider values and user-curve widget values if Bokeh is loaded
        if (typeof Bokeh !== "undefined" && Bokeh.documents.length > 0) {
            const doc = Bokeh.documents[0];

            const sliderX = doc.get_model_by_name("slider_x");
            const sliderY = doc.get_model_by_name("slider_y");
            const sliderWidth = doc.get_model_by_name("slider_width");
            const sliderHeight = doc.get_model_by_name("slider_height");

            if (sliderX) state.slider_x = sliderX.value;
            if (sliderY) state.slider_y = sliderY.value;
            if (sliderWidth) state.slider_width = sliderWidth.value;
            if (sliderHeight) state.slider_height = sliderHeight.value;

            // Per-user-curve Bokeh widgets
            state.userCurves = {};
            state.userRowsVisible = {};
            state.userFiles = {};
            USER_CURVE_LABELS.forEach((label, idx) => {
                const u = {};

                const colorPicker = doc.get_model_by_name(`color_${label}`);
                const styleSelector = doc.get_model_by_name(`style_${label}`);
                const labelInput = doc.get_model_by_name(`label_text_${label}`);
                const labelSizeInput = doc.get_model_by_name(`label_size_${label}`);
                const labelX = doc.get_model_by_name(`label_x_${label}`);
                const labelY = doc.get_model_by_name(`label_y_${label}`);
                const labelAngle = doc.get_model_by_name(`label_angle_${label}`);

                if (colorPicker) u.color = colorPicker.color;
                if (styleSelector != null)
                    u.style = styleSelector.active;
                if (labelInput) u.label_text = labelInput.value;
                if (labelSizeInput) u.label_size = labelSizeInput.value;
                if (labelX != null) u.label_x = labelX.value;
                if (labelY != null) u.label_y = labelY.value;
                if (labelAngle != null) u.label_angle = labelAngle.value;

                // Save which user-curve rows are visible and the last uploaded filename
                const row = document.getElementById(`user-curve-${idx + 1}`);
                if (row) {
                    state.userRowsVisible[label] = (row.style.display !== 'none');
                }
                const input = document.getElementById(`csvfile${idx + 1}`);
                if (input && input.files && input.files.length > 0) {
                    state.userFiles[label] = input.files[0].name;
                }

                if (Object.keys(u).length > 0) {
                    state.userCurves[label] = u;
                }
            });
        }

        localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (ex) {
        console.warn("Could not save state:", ex);
    }
}

/**
 * Restore UI state from localStorage.  After restoring checkboxes the
 * plot is updated via calls to updatePlot.  Slider values are restored
 * directly on the corresponding Bokeh models.  This function should
 * be called after Bokeh has loaded its documents.
 */
function restoreState() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return;
        const state = JSON.parse(raw);

        // 1) Restore checkboxes and update plot visibility
        if (state.checked) {
            state.checked.forEach(item => {
                const cb = document.getElementById(item.id);
                if (cb) {
                    cb.checked = item.checked;
                    // This will set the corresponding glyphs visible/hidden.
                    updatePlot(item.id);
                }
            });
        }

        // 2) Restore visibility of user-curve rows first, so their inputs exist
        if (state.userRowsVisible) {
            USER_CURVE_LABELS.forEach((label, idx) => {
                const row = document.getElementById(`user-curve-${idx + 1}`);
                if (!row) return;
                if (state.userRowsVisible[label]) {
                  row.style.display = '';
                }
                else {
                  row.style.display = 'none'
                }
            });
        }

        // 3) Restore sliders
        if (typeof Bokeh !== "undefined" && Bokeh.documents.length > 0) {
            const doc = Bokeh.documents[0];

            const sliderX = doc.get_model_by_name("slider_x");
            const sliderY = doc.get_model_by_name("slider_y");
            const sliderWidth = doc.get_model_by_name("slider_width");
            const sliderHeight = doc.get_model_by_name("slider_height");

            if (typeof state.slider_x !== "undefined" && sliderX)
                sliderX.value = state.slider_x;
            if (typeof state.slider_y !== "undefined" && sliderY)
                sliderY.value = state.slider_y;
            if (typeof state.slider_width !== "undefined" && sliderWidth)
                sliderWidth.value = state.slider_width;
            if (typeof state.slider_height !== "undefined" && sliderHeight)
                sliderHeight.value = state.slider_height;

            // Restore per-user-curve widget values
            if (state.userCurves) {
                USER_CURVE_LABELS.forEach((label) => {
                    const u = state.userCurves[label];
                    if (!u) return;

                    const colorPicker = doc.get_model_by_name(`color_${label}`);
                    const styleSelector = doc.get_model_by_name(`style_${label}`);
                    const labelInput = doc.get_model_by_name(`label_text_${label}`);
                    const labelSizeInput =
                        doc.get_model_by_name(`label_size_${label}`);
                    const labelX = doc.get_model_by_name(`label_x_${label}`);
                    const labelY = doc.get_model_by_name(`label_y_${label}`);
                    const labelAngle = doc.get_model_by_name(
                        `label_angle_${label}`,
                    );

                    if (colorPicker && typeof u.color === "string")
                        colorPicker.color = u.color;
                    if (styleSelector && typeof u.style !== "undefined")
                        styleSelector.active = u.style;
                    if (labelInput && typeof u.label_text === "string")
                        labelInput.value = u.label_text;
                    if (labelSizeInput && typeof u.label_size === "string")
                        labelSizeInput.value = u.label_size;
                    if (labelX && typeof u.label_x !== "undefined")
                        labelX.value = u.label_x;
                    if (labelY && typeof u.label_y !== "undefined")
                        labelY.value = u.label_y;
                    if (labelAngle && typeof u.label_angle !== "undefined")
                        labelAngle.value = u.label_angle;
                    // Changing these widget values will automatically
                    // trigger the Python callbacks and update annotation_source,
                    // curves_dict, label tilt, etc.
                });
            }
        }

        // 4) Sync visibility of the user-curve Bokeh panels
        if (typeof Bokeh !== 'undefined' &&
            Bokeh.documents &&
            Bokeh.documents.length > 0) {

            const doc = Bokeh.documents[0];

            USER_CURVE_LABELS.forEach((label, idx) => {
                const row = document.getElementById(`user-curve-${idx + 1}`);
                if (!row) return;

                // This Bokeh layout contains the color picker, style selector,
                // label sliders, etc. for this user curve.
                const panel = doc.get_model_by_name(`panel2_${label}`);
                if (panel) {
                    panel.visible = (row.style.display !== 'none')
                }
            });
        }

        // 5) Restore last-uploaded filenames (informational only)
        if (state.userFiles) {
            USER_CURVE_LABELS.forEach((label, idx) => {
                const name = state.userFiles[label];
                if (!name) return;
                const span = document.getElementById(`csvfile${idx + 1}-name`);
                if (span) {
                    span.textContent = `Last uploaded: ${name}`;
                }
            });
        }

        // 6) force plot update
        USER_CURVE_LABELS.forEach(label => {
          updatePlot(label)
        });

    } catch (ex) {
        console.warn("Could not restore state:", ex);
    }
}







// Define the labels you *do not* want selected on first load.
// These should match exactly the `value`/`id` attributes in index.html.
const curvesToShowByDefault = [
  'LIGO',
  'Holometer',
  'BAW 1',

  'DMRadio-GUT',
  'DMRadio-GUT-res',
  'DMRadio-m3',
  'DMRADIO-m3-res',
  'ADMX',
  'SQMS',
  'MAGO',
  'MAGO (res)',
  'Lev. sens. 1m',
  'Madmax',
  'Madmax (res)',
  'BAW 2',
  'DALI PT',
  'DALI PT2',

  'Mag. Weber bars',
  'Mag. Weber bars (res)',
  'magnon 2',
  'magnon',
  'LF IAXO-HET',
  'LIGO HF',
  'DALI II',
  'Lev. sens. 100m',
  'Lev. SC 1g',
  'Lev. SC 30kg'
];

function defaultSelectIfNoState() {
  const raw = localStorage.getItem('hfgw_state');
  let shouldDefault = true;

  if (raw) {
    try {
      const saved = JSON.parse(raw);
      if (saved && saved.checked && saved.checked.length > 0) {
        shouldDefault = false;
      }
    } catch (_) {}
  }

  if (!shouldDefault) return;

  document
    .querySelectorAll('.form-check-input[type="checkbox"]')
    .forEach(cb => {
      const label = cb.getAttribute('value') || cb.id || '';
      // only tick if it’s in the white list
      if (curvesToShowByDefault.includes(label)) {
        cb.checked = true;
        updatePlot(label);
      }
    });
}

// Helper: run callback when the first Bokeh document has finished
// rendering (is "idle").  It polls for Bokeh.documents to exist, then
// either calls the callback immediately (if doc.is_idle) or connects
// via the document's idle signal.
function whenBokehIdle(callback) {
  const poll = setInterval(() => {
    if (window.Bokeh && Bokeh.documents && Bokeh.documents.length > 0) {
      clearInterval(poll);
      const doc = Bokeh.documents[0];
      // Bokeh 3.x exposes `is_idle` and an `.idle` signal
      if (doc.is_idle) {
        callback();
      } else {
        doc.idle.connect(callback);
      }
    }
  }, 50);
}

document.addEventListener('DOMContentLoaded', () => {
  whenBokehIdle(() => {
    restoreState();
    defaultSelectIfNoState();
  });

  const resetBtn = document.getElementById('reset-button');
  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      window.removeEventListener('beforeunload', saveState);
                                        // prevent new save upon realod
      localStorage.removeItem('hfgw_state');
      location.reload();
    });
  }
});


// Attach events when the DOM is ready
document.addEventListener("DOMContentLoaded", function () {
    // Set up upload form handlers for each user curve slot
    document.querySelectorAll('.upload-form').forEach(form => {
        form.addEventListener('submit', function (e) {
            e.preventDefault();
            const index = form.getAttribute('data-curve-index');
            const fileField = form.querySelector('.csvfile');
            if (!fileField || !fileField.files.length) {
                alert("Please select a file.");
                return;
            }
            const formData = new FormData();
            formData.append("csvfile", fileField.files[0]);
            formData.append("curve_index", index);
            fetch("/Shplot/upload", {
                method: "POST",
                body: formData
            }).then(response => {
                if (response.ok) {
                    console.log("Upload complete for curve", index);
                    // make sure plot visibility is consistent by triggering update
                    const label = (index === "1") ? "Your curve" : `Your curve ${index}`;
                    updatePlot(label);
                } else {
                    console.error("Upload failed for curve", index);
                }
            }).catch(err => {
                console.error("Error uploading curve", index, err);
            });
        });
    });
    // Handle adding additional user curve slots
    const addBtn = document.getElementById('add-curve-btn');
    if (addBtn) {
        addBtn.addEventListener('click', function () {
            // Find the first hidden user curve row and show it
            const rows = document.querySelectorAll('.user-curve-row');
            for (let i = 0; i < rows.length; i++) {
                if (rows[i].style.display === 'none') {
                    rows[i].style.display = '';
                    return;
                }
            }
            alert('No additional slots available.');
        });
    }

    // Save state when leaving the page
    window.addEventListener('beforeunload', saveState);
});
