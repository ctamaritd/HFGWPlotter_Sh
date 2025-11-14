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

function updatePlot(button_label) {
    console.log(button_label);

    const checkbox = document.getElementById(button_label);
    const isChecked = checkbox && checkbox.checked;

    const glyph = Bokeh.documents[0].get_model_by_name(button_label);
    if (glyph) {
        glyph.visible = isChecked;
    }
    const glyph2 = Bokeh.documents[0].get_model_by_name(`lollipop_${button_label}`);
    if (glyph2) {
        glyph2.visible = isChecked;
    }
    const glyph3 = Bokeh.documents[0].get_model_by_name(`panel2_${button_label}`);
    if (glyph3) {
        glyph3.visible = isChecked;
    }
    const annotation = Bokeh.documents[0].get_model_by_name(`annotation_${button_label}`);
    if (annotation) {
        annotation.visible = !annotation.visible;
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
//function saveState() {
//    try {
//        const state = {};
//        // collect checkbox states
//        state.checked = [];
//        document.querySelectorAll('.form-check-input[type="checkbox"]').forEach(cb => {
//            if (cb.checked) {
//                state.checked.push({ id: cb.id, checked: true });
//            }
//        });
//        // likewise gather slider values…
//        const hasSliders =
//            sliderX || sliderY || sliderWidth || sliderHeight;
//        // only persist if there is any checked box or a slider value is set
//        if (state.checked.length > 0 || hasSliders) {
//            localStorage.setItem('hfgw_state', JSON.stringify(state));
//        } else {
//            localStorage.removeItem('hfgw_state');
//        }
//    } catch (ex) {
//        console.warn('Could not save state:', ex);
//    }
//}


function saveState() {
    try {
        const state = {};
        // Save checkbox states
        state.checked = [];
        document.querySelectorAll('.form-check-input[type="checkbox"]').forEach(cb => {
            state.checked.push({ id: cb.id, checked: cb.checked });
        });
        // Save slider values if Bokeh is loaded
        if (typeof Bokeh !== 'undefined' && Bokeh.documents.length > 0) {
            const doc = Bokeh.documents[0];
            const sliderX = doc.get_model_by_name('slider_x');
            const sliderY = doc.get_model_by_name('slider_y');
            const sliderWidth = doc.get_model_by_name('slider_width');
            const sliderHeight = doc.get_model_by_name('slider_height');
            if (sliderX) state.slider_x = sliderX.value;
            if (sliderY) state.slider_y = sliderY.value;
            if (sliderWidth) state.slider_width = sliderWidth.value;
            if (sliderHeight) state.slider_height = sliderHeight.value;
        }
        localStorage.setItem('hfgw_state', JSON.stringify(state));
    } catch (ex) {
        console.warn('Could not save state:', ex);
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
        const raw = localStorage.getItem('hfgw_state');
        if (!raw) return;
        const state = JSON.parse(raw);
        // Restore checkboxes and update plot
        if (state.checked) {
            state.checked.forEach(item => {
                const cb = document.getElementById(item.id);
                if (cb) {
                    cb.checked = item.checked;
                    // Only trigger plot update for user‑selected curves; ignore if unchecked
                    updatePlot(item.id);
                }
            });
        }
        // Restore sliders
        if (typeof Bokeh !== 'undefined' && Bokeh.documents.length > 0) {
            const doc = Bokeh.documents[0];
            const sliderX = doc.get_model_by_name('slider_x');
            const sliderY = doc.get_model_by_name('slider_y');
            const sliderWidth = doc.get_model_by_name('slider_width');
            const sliderHeight = doc.get_model_by_name('slider_height');
            if (state.slider_x && sliderX) sliderX.value = state.slider_x;
            if (state.slider_y && sliderY) sliderY.value = state.slider_y;
            if (typeof state.slider_width !== 'undefined' && sliderWidth) sliderWidth.value = state.slider_width;
            if (typeof state.slider_height !== 'undefined' && sliderHeight) sliderHeight.value = state.slider_height;
        }
    } catch (ex) {
        console.warn('Could not restore state:', ex);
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

  window.addEventListener('beforeunload', saveState);
});


//// Run after Bokeh autoload finishes attaching the plot to the DOM
//window.addEventListener('DOMContentLoaded', () => {
//  // Let Bokeh mount first
//  setTimeout(defaultSelectIfNoState, 3000); //FIXME 300
//});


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
    // Defer restoring state until after Bokeh has initialised
//    setTimeout(function () {
//        restoreState();
//    }, 1000);
    // Save state when leaving the page
//    window.addEventListener('beforeunload', saveState);
});
