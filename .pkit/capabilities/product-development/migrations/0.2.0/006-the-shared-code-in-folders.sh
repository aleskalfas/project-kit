#!/usr/bin/env bash
# product-development 0.2.0 — structural: the-shared-code-in-folders.
#
# The capability's shared code went from one flat folder, `scripts/_lib/`, into
# folders by what each module is for, and each style, script, list of limits
# and sample drawing from `pages/`, `explorer/`, `sketching/` and `pictures/`
# to beside the module that reads it. All of it arrives with the capability's
# own files. This script removes the old ones, which a project that tried a
# candidate may still hold and nothing reads any more, and then the folders
# that leaves empty.
#
# Idempotent: a file goes only where its new place holds the one that took its
# place, and any other is left as it is.

set -euo pipefail

: "${ROOT:?ROOT must be set by the upgrade runtime}"

capability="$ROOT/.pkit/capabilities/product-development"
removed=0

# files <folder of _lib> <old place>...: each lies in that folder now.
files() {
    local folder="$capability/scripts/_lib/$1" old
    shift
    for old in "$@"; do
        if [ -f "$capability/$old" ] && [ -f "$folder/${old##*/}" ]; then
            rm "$capability/$old"
            removed=$((removed + 1))
        fi
    done
}

# modules <folder of _lib> <name>...: each lay directly in _lib.
modules() {
    local folder="$1" name
    shift
    for name in "$@"; do
        files "$folder" "scripts/_lib/$name.py"
    done
}

modules common \
    config emitting findings given_document ids layout listing location markup \
    model numbering phrasing plain_text reading root workspace writes
modules records \
    acting canonical confirmation editing fingerprint holding kinds look \
    record_looks recording references resting risk starting support uses words
modules records/shaping \
    shaping shaping_checks shaping_copy shaping_lines shaping_writes
modules records/elements \
    element_checks element_lines element_values element_writes elements
modules research \
    copies evidence note_document notes sentences
modules pictures \
    field_pictures part_pictures picture_acts picture_checks picture_limits \
    picture_rights picture_things picture_yes project_picture_lines \
    project_pictures report_pictures
modules pictures/taking \
    fetching in_time page_pictures picture_taking redrawing site_turns \
    web_address
modules pictures/looking \
    look_document looking_again picture_description picture_looking \
    picture_viewer
modules real_use \
    cited draft_values drafts field_picture_lines kept_pictures persons_yes
modules real_use/places \
    field_place_checks field_place_commits field_place_document \
    field_place_draft_lines field_place_drafts field_place_lines \
    field_place_namers field_place_repeats field_place_waiting \
    field_place_writes field_places things_at_places uncommitted
modules real_use/models \
    field_comparison field_model_checks field_model_document \
    field_model_draft_lines field_model_drafts field_model_lines \
    field_model_names field_model_waiting field_model_writes field_models \
    picture_models
modules sketches \
    drawing_decided drawn_on sketch_decided sketch_lines sketch_looks \
    sketch_marks sketch_style sketch_versions sketches
modules sketches/requests \
    sketch_anew_writes sketch_asked sketch_drawable sketch_field_pictures \
    sketch_redraw_writes sketch_request_asking sketch_request_checks \
    sketch_request_lines sketch_request_writes sketch_requests \
    sketch_start_pictures
modules sketches/checks \
    script_uses sketch_carried_checks sketch_checks sketch_faults \
    sketch_field_picture_checks sketch_hand_back_checks sketch_limits \
    sketch_note_checks sketch_outside_checks sketch_part_checks sketch_placing \
    sketch_placing_checks sketch_redraw_checks sketch_view_checks \
    sketch_view_names sketch_whole_check stylesheet transforms
modules sketches/opening \
    browser browser_folder sketch_alone sketch_beside sketch_open_checks \
    sketch_opened_lines sketch_opening sketch_pictures sketch_planted \
    sketch_reading sketch_states
modules sketches/saving \
    sketch_before sketch_folder sketch_handed sketch_page sketch_saved \
    sketch_saved_checks sketch_saving
modules sketches/kept_views \
    kept_pages kept_view_checks kept_view_lines kept_view_page kept_views \
    may_stand view_writes
modules application \
    checks running splitting
modules application/status \
    looks record_lines
modules application/second_look \
    picture_unnumbered second_looks waiting_descriptions
modules application/explorer \
    explorer_document explorer_frames explorer_history explorer_names \
    explorer_sketches explorer_views
modules pages \
    person_page
modules pages/base \
    page_base page_text
modules pages/blocks \
    picture_card picture_frame picture_numbers picture_purposes picture_strips \
    statement_markup
modules pages/pictures \
    pictures_page
modules pages/places \
    compared_models comparison_board comparison_table comparison_views \
    control_section known_at_model model_section models_beside \
    of_no_compared_model place_pictures place_section places_page thing_markup
modules pages/explorer \
    explorer_page explorer_parts

files pictures \
    pictures/limits.yaml
files sketches \
    sketching/default-style.html sketching/default-style.md
files sketches/checks \
    sketching/limits.yaml
files sketches/opening \
    sketching/alone.js sketching/reading.js
files sketches/saving \
    sketching/page.css sketching/page.js
files application/explorer \
    explorer/relay.js
files pages/base \
    pages/base.css
files pages/blocks \
    pages/blocks/picture_frame.css pages/blocks/picture_numbers.css \
    pages/blocks/statement_markup.css
files pages/pictures \
    pages/pictures.css
files pages/places \
    pages/places.css
files pages/explorer \
    explorer/1-dom.js explorer/2-words.js explorer/3-frames.js \
    explorer/3-picked.js explorer/3-sketches.js explorer/4-history.js \
    explorer/5-things.js explorer/6-list-place.js explorer/6-overviews.js \
    explorer/7-explorer.js explorer/body.html explorer/page.css

for folder in explorer sketching pages/blocks pages; do
    if [ -d "$capability/$folder" ] && [ -z "$(ls -A "$capability/$folder")" ]; then
        rmdir "$capability/$folder"
    fi
done

if [ "$removed" -gt 0 ]; then
    echo "  removed  $removed files of product-development's shared code from their old places"
fi
