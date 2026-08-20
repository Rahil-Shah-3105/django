const logger = console;
/*global SelectBox, gettext, ngettext, interpolate, quickElement, SelectFilter*/
/*
SelectFilter2 - Turns a multiple-select box into a filter interface.

Requires core.js and SelectBox.js.
*/
"use strict";
{
    window.SelectFilter = {
        init: function (field_id, field_name, is_stacked) {
			logger.debug(`>>> Entering init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked})`);
            if (field_id.match(/__prefix__/)) {
                // Don't initialize on empty forms.
                return;
            }
            const from_box = document.getElementById(field_id);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): from_box → ${from_box}`);
            from_box.id += "_from"; // change its ID
            from_box.className = "filtered";
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): from_box.className → ${from_box.className}`);
            from_box.setAttribute("aria-labelledby", field_id + "_from_label");
            from_box.setAttribute(
                "aria-describedby",
                `${field_id}_helptext ${field_id}_choose_helptext`,
            );

            // <div class="selector"> or <div class="selector stacked">
            const selector_div = quickElement("div", from_box.parentNode);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_div → ${selector_div}`);
            // Make sure the selector div appears between the label and the add link.
            from_box.parentNode.insertBefore(
                selector_div,
                from_box.nextSibling,
            );
            selector_div.className = is_stacked
                ? "selector stacked"
                : "selector";

			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_div.className → ${selector_div.className}`);
            // <div class="selector-available">
            const selector_available = quickElement("div", selector_div);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_available → ${selector_available}`);
            selector_available.className = "selector-available";
            const selector_available_title = quickElement(
                "div",
                selector_available,
            );
            selector_available_title.id = field_id + "_from_title";
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_available.className → ${selector_available.className}`);
            selector_available_title.className = "selector-available-title";
            quickElement(
                "label",
                selector_available_title,
                interpolate(gettext("Available %s") + " ", [field_name]),
                "id",
                field_id + "_from_label",
                "for",
                field_id + "_from",
            );
            quickElement(
                "p",
                selector_available_title,
                interpolate(
                    gettext(
                        'Choose %s by selecting them and then select the "Choose" arrow button.',
                    ),
                    [field_name],
                ),
                "id",
                `${field_id}_choose_helptext`,
                "class",
                "helptext",
            );

            const filter_p = quickElement(
                "p",
                selector_available,
                "",
                "id",
                field_id + "_filter",
            );
            filter_p.className = "selector-filter";

            const search_filter_label = quickElement(
                "label",
                filter_p,
                "",
                "for",
                field_id + "_input",
            );

            quickElement(
                "span",
                search_filter_label,
                "",
                "class",
                "help-tooltip search-label-icon",
                "aria-label",
                interpolate(
                    gettext(
                        "Type into this box to filter down the list of available %s.",
                    ),
                    [field_name],
                ),
            );

			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_available_title.id → ${selector_available_title.id}`);
            filter_p.appendChild(document.createTextNode(" "));

            const filter_input = quickElement(
                "input",
                filter_p,
                "",
                "type",
                "text",
                "placeholder",
                gettext("Filter"),
            );
            filter_input.id = field_id + "_input";
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_available_title.className → ${selector_available_title.className}`);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): filter_p.className → ${filter_p.className}`);

            selector_available.appendChild(from_box);
            const choose_all = quickElement(
                "button",
                selector_available,
                interpolate(gettext("Choose all %s"), [field_name]),
                "id",
                field_id + "_add_all",
                "class",
                "selector-chooseall",
                "type",
                "button",
            );

			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): filter_input.id → ${filter_input.id}`);
            // <ul class="selector-chooser">
            const selector_chooser = quickElement("ul", selector_div);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_chooser → ${selector_chooser}`);
            selector_chooser.className = "selector-chooser";
            const add_button = quickElement(
                "button",
                quickElement("li", selector_chooser),
                interpolate(gettext("Choose selected %s"), [field_name]),
                "id",
                field_id + "_add",
                "class",
                "selector-add",
                "type",
                "button",
            );
            const remove_button = quickElement(
                "button",
                quickElement("li", selector_chooser),
                interpolate(gettext("Remove selected %s"), [field_name]),
                "id",
                field_id + "_remove",
                "class",
                "selector-remove",
                "type",
                "button",
            );

			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_chooser.className → ${selector_chooser.className}`);
            // <div class="selector-chosen">
            const selector_chosen = quickElement(
                "div",
                selector_div,
                "",
                "id",
                field_id + "_selector_chosen",
            );
            selector_chosen.className = "selector-chosen";
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_chosen.className → ${selector_chosen.className}`);
            const selector_chosen_title = quickElement("div", selector_chosen);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_chosen_title → ${selector_chosen_title}`);
            selector_chosen_title.className = "selector-chosen-title";
            selector_chosen_title.id = field_id + "_to_title";
            quickElement(
                "label",
                selector_chosen_title,
                interpolate(gettext("Chosen %s") + " ", [field_name]),
                "id",
                field_id + "_to_label",
                "for",
                field_id + "_to",
            );
            quickElement(
                "p",
                selector_chosen_title,
                interpolate(
                    gettext(
                        'Remove %s by selecting them and then select the "Remove" arrow button.',
                    ),
                    [field_name],
                ),
                "id",
                `${field_id}_remove_helptext`,
                "class",
                "helptext",
            );

            const filter_selected_p = quickElement(
                "p",
                selector_chosen,
                "",
                "id",
                field_id + "_filter_selected",
            );
            filter_selected_p.className = "selector-filter";

            const search_filter_selected_label = quickElement(
                "label",
                filter_selected_p,
                "",
                "for",
                field_id + "_selected_input",
            );

            quickElement(
                "span",
                search_filter_selected_label,
                "",
                "class",
                "help-tooltip search-label-icon",
                "aria-label",
                interpolate(
                    gettext(
                        "Type into this box to filter down the list of selected %s.",
                    ),
                    [field_name],
                ),
            );

			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_chosen_title.className → ${selector_chosen_title.className}`);
            filter_selected_p.appendChild(document.createTextNode(" "));

            const filter_selected_input = quickElement(
                "input",
                filter_selected_p,
                "",
                "type",
                "text",
                "placeholder",
                gettext("Filter"),
            );
            filter_selected_input.id = field_id + "_selected_input";

            quickElement(
                "select",
                selector_chosen,
                "",
                "id",
                field_id + "_to",
                "multiple",
                "",
                "size",
                from_box.size,
                "name",
                from_box.name,
                "aria-labelledby",
                field_id + "_to_label",
                "aria-describedby",
                `${field_id}_helptext ${field_id}_remove_helptext`,
                "class",
                "filtered",
            );
            const warning_footer = quickElement(
                "div",
                selector_chosen,
                "",
                "class",
                "list-footer-display",
            );
            quickElement(
                "span",
                warning_footer,
                "",
                "id",
                field_id + "_list-footer-display-text",
            );
            quickElement(
                "span",
                warning_footer,
                " " + gettext("(click to clear)"),
                "class",
                "list-footer-display__clear",
            );
            const clear_all = quickElement(
                "button",
                selector_chosen,
                interpolate(gettext("Remove all %s"), [field_name]),
                "id",
                field_id + "_remove_all",
                "class",
                "selector-clearall",
                "type",
                "button",
            );

			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): selector_chosen_title.id → ${selector_chosen_title.id}`);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): filter_selected_p.className → ${filter_selected_p.className}`);
			logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): filter_selected_input.id → ${filter_selected_input.id}`);
            from_box.name = from_box.name + "_old";

            // Set up the JavaScript event handlers for the select box filter interface
            const move_selection = function (e, elem, move_func, from, to) {
                if (!elem.hasAttribute("disabled")) {
					logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): from_box.name → ${from_box.name}`);
                    move_func(from, to);
                    SelectFilter.refresh_icons(field_id);
                    SelectFilter.refresh_filtered_selects(field_id);
                    SelectFilter.refresh_filtered_warning(field_id);
                }
                e.preventDefault();
				logger.debug(`<<< Exiting move_selection(e=${e},elem=${elem},move_func=${move_func},from=${from},to=${to})`);
            };
            choose_all.addEventListener("click", function (e) {
				logger.debug('>>> Entering addEventListener()');
                move_selection(
                    e,
                    this,
                    SelectBox.move_all,
                    field_id + "_from",
                    field_id + "_to",
                );
            });
            add_button.addEventListener("click", function (e) {
                move_selection(
                    e,
                    this,
                    SelectBox.move,
                    field_id + "_from",
                    field_id + "_to",
                );
            });
            remove_button.addEventListener("click", function (e) {
                move_selection(
                    e,
                    this,
                    SelectBox.move,
                    field_id + "_to",
                    field_id + "_from",
                );
            });
            clear_all.addEventListener("click", function (e) {
                move_selection(
                    e,
                    this,
                    SelectBox.move_all,
                    field_id + "_to",
                    field_id + "_from",
                );
            });
            warning_footer.addEventListener("click", function (e) {
                filter_selected_input.value = "";
                SelectBox.filter(field_id + "_to", "");
                SelectFilter.refresh_filtered_warning(field_id);
                SelectFilter.refresh_icons(field_id);
            });
            filter_input.addEventListener("keypress", function (e) {
				logger.debug(`init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked}): filter_selected_input.value → ${filter_selected_input.value}`);
                SelectFilter.filter_key_press(e, field_id, "_from", "_to");
            });
			logger.debug(`addEventListener(): field.required → ${field.required}`);
            filter_input.addEventListener("keyup", function (e) {
                SelectFilter.filter_key_up(e, field_id, "_from");
            });
            filter_input.addEventListener("keydown", function (e) {
                SelectFilter.filter_key_down(e, field_id, "_from", "_to");
            });
            filter_selected_input.addEventListener("keypress", function (e) {
                SelectFilter.filter_key_press(e, field_id, "_to", "_from");
            });
            filter_selected_input.addEventListener("keyup", function (e) {
                SelectFilter.filter_key_up(
                    e,
                    field_id,
                    "_to",
                    "_selected_input",
                );
            });
            filter_selected_input.addEventListener("keydown", function (e) {
                SelectFilter.filter_key_down(e, field_id, "_to", "_from");
            });
            selector_div.addEventListener("change", function (e) {
                if (e.target.tagName === "SELECT") {
                    SelectFilter.refresh_icons(field_id);
                }
            });
            selector_div.addEventListener("dblclick", function (e) {
                if (e.target.tagName === "OPTION") {
                    if (e.target.closest("select").id === field_id + "_to") {
                        SelectBox.move(field_id + "_to", field_id + "_from");
                    } else {
                        SelectBox.move(field_id + "_from", field_id + "_to");
                    }
                    SelectFilter.refresh_icons(field_id);
                }
            });
            from_box.closest("form").addEventListener("submit", function () {
                SelectBox.filter(field_id + "_to", "");
                SelectBox.select_all(field_id + "_to");
            });
            SelectBox.init(field_id + "_from");
            SelectBox.init(field_id + "_to");
            // Move selected from_box options to to_box
            SelectBox.move(field_id + "_from", field_id + "_to");

            // Initial icon refresh
            SelectFilter.refresh_icons(field_id);
			logger.debug(`<<< Exiting init(field_id=${field_id},field_name=${field_name},is_stacked=${is_stacked})`);
        },
        any_selected: function (field) {
			logger.debug(`>>> Entering any_selected(field=${field})`);
            // Temporarily add the required attribute and check validity.
            field.required = true;
            const any_selected = field.checkValidity();
            field.required = false;
			logger.debug(`any_selected(field=${field}): field.required → ${field.required}`);
			logger.debug(`<<< Exiting any_selected(field=${field})`);
            return any_selected;
        },
        refresh_filtered_warning: function (field_id) {
			logger.debug(`>>> Entering refresh_filtered_warning(field_id=${field_id})`);
            const count = SelectBox.get_hidden_node_count(field_id + "_to");
            const selector = document.getElementById(
                field_id + "_selector_chosen",
            );
            const warning = document.getElementById(
                field_id + "_list-footer-display-text",
            );
            selector.className = selector.className.replace(
                "selector-chosen--with-filtered",
                "",
            );
            warning.textContent = interpolate(
                ngettext(
                    "%s selected option not visible",
                    "%s selected options not visible",
                    count,
                ),
                [count],
            );
            if (count > 0) {
				logger.debug(`refresh_filtered_warning(field_id=${field_id}): count → ${count}`);
                selector.className += " selector-chosen--with-filtered";
            }
			logger.debug(`<<< Exiting refresh_filtered_warning(field_id=${field_id})`);
        },
        refresh_filtered_selects: function (field_id) {
			logger.debug(`>>> Entering refresh_filtered_selects(field_id=${field_id})`);
            SelectBox.filter(
                field_id + "_from",
                document.getElementById(field_id + "_input").value,
            );
            SelectBox.filter(
                field_id + "_to",
                document.getElementById(field_id + "_selected_input").value,
            );
			logger.debug(`<<< Exiting refresh_filtered_selects(field_id=${field_id})`);
        },
        refresh_icons: function (field_id) {
			logger.debug(`>>> Entering refresh_icons(field_id=${field_id})`);
            const from = document.getElementById(field_id + "_from");
            const to = document.getElementById(field_id + "_to");
            // Disabled if no items are selected.
            document.getElementById(field_id + "_add").disabled =
                !SelectFilter.any_selected(from);
            document.getElementById(field_id + "_remove").disabled =
                !SelectFilter.any_selected(to);
				logger.debug(`refresh_icons(field_id=${field_id}): from → ${from}`);
				logger.debug(`refresh_icons(field_id=${field_id}): to → ${to}`);
            // Disabled if the corresponding box is empty.
            document.getElementById(field_id + "_add_all").disabled =
                !from.querySelector("option");
            document.getElementById(field_id + "_remove_all").disabled =
                !to.querySelector("option");
				logger.debug(`<<< Exiting refresh_icons(field_id=${field_id})`);
        },
        filter_key_press: function (event, field_id, source, target) {
			logger.debug(`>>> Entering filter_key_press(event=${event},field_id=${field_id},source=${source},target=${target})`);
            const source_box = document.getElementById(field_id + source);
            // don't submit form if user pressed Enter
            if (
                (event.which && event.which === 13) ||
                (event.keyCode && event.keyCode === 13)
            ) {
				logger.debug(`filter_key_press(event=${event},field_id=${field_id},source=${source},target=${target}): source_box → ${source_box}`);
                source_box.selectedIndex = 0;
				logger.debug(`filter_key_press(event=${event},field_id=${field_id},source=${source},target=${target}): source_box.selectedIndex → ${source_box.selectedIndex}`);
                SelectBox.move(field_id + source, field_id + target);
                source_box.selectedIndex = 0;
                event.preventDefault();
				logger.debug(`<<< Exiting filter_key_press(event=${event},field_id=${field_id},source=${source},target=${target})`);
            }
        },
        filter_key_up: function (event, field_id, source, filter_input) {
            const input = filter_input || "_input";
            const source_box = document.getElementById(field_id + source);
            const temp = source_box.selectedIndex;
            SelectBox.filter(
                field_id + source,
                document.getElementById(field_id + input).value,
            );
            source_box.selectedIndex = temp;
            SelectFilter.refresh_filtered_warning(field_id);
            SelectFilter.refresh_icons(field_id);
			logger.debug(`<<< Exiting filter_key_up(event=${event},field_id=${field_id},source=${source},filter_input=${filter_input})`);
        },
        filter_key_down: function (event, field_id, source, target) {
			logger.debug(`>>> Entering filter_key_down(event=${event},field_id=${field_id},source=${source},target=${target})`);
            const source_box = document.getElementById(field_id + source);
            // right key (39) or left key (37)
            const direction = source === "_from" ? 39 : 37;
			logger.debug(`filter_key_down(event=${event},field_id=${field_id},source=${source},target=${target}): source_box → ${source_box}`);
            // right arrow -- move across
            if (
                (event.which && event.which === direction) ||
                (event.keyCode && event.keyCode === direction)
            ) {
				logger.debug(`filter_key_down(event=${event},field_id=${field_id},source=${source},target=${target}): direction → ${direction}`);
                const old_index = source_box.selectedIndex;
                SelectBox.move(field_id + source, field_id + target);
                SelectFilter.refresh_filtered_selects(field_id);
                SelectFilter.refresh_filtered_warning(field_id);
                source_box.selectedIndex =
                    old_index === source_box.length
                        ? source_box.length - 1
                        : old_index;
                return;
            }
            // down arrow -- wrap around
            if (
                (event.which && event.which === 40) ||
                (event.keyCode && event.keyCode === 40)
            ) {
                source_box.selectedIndex =
                    source_box.length === source_box.selectedIndex + 1
                        ? 0
                        : source_box.selectedIndex + 1;
            }
            // up arrow -- wrap around
            if (
                (event.which && event.which === 38) ||
                (event.keyCode && event.keyCode === 38)
            ) {
                source_box.selectedIndex =
                    source_box.selectedIndex === 0
                        ? source_box.length - 1
                        : source_box.selectedIndex - 1;
            }
        },
    };

    window.addEventListener("load", function (e) {
        document
            .querySelectorAll("select.selectfilter, select.selectfilterstacked")
            .forEach(function (el) {
                const data = el.dataset;
                SelectFilter.init(
                    el.id,
                    data.fieldName,
                    parseInt(data.isStacked, 10),
                );
            });
    });
}
