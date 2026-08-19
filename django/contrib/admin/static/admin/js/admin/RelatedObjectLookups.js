const logger = console;
/*global SelectBox, interpolate*/
// Handles related-objects functionality: lookup link for raw_id_fields
// and Add Another links.
"use strict";
{
    const $ = django.jQuery;
    let popupIndex = 0;
    const relatedWindows = [];

    function dismissChildPopups() {
		logger.debug('>>> Entering dismissChildPopups()');
        relatedWindows.forEach(function (win) {
			logger.debug('>>> Entering forEach()');
            if (!win.closed) {
                win.dismissChildPopups();
                win.close();
				logger.debug('<<< Exiting forEach()');
            }
        });
		logger.debug('<<< Exiting dismissChildPopups()');
    }

    function setPopupIndex() {
		logger.debug('>>> Entering setPopupIndex()');
        if (document.getElementsByName("_popup").length > 0) {
            const index = window.name.lastIndexOf("__") + 2;
            popupIndex = parseInt(window.name.substring(index));
        } else {
            popupIndex = 0;
			logger.debug('<<< Exiting setPopupIndex()');
        }
    }

    function addPopupIndex(name) {
		logger.debug(`>>> Entering addPopupIndex(name=${name})`);
		logger.debug(`<<< Exiting addPopupIndex(name=${name})`);
        return name + "__" + (popupIndex + 1);
    }

    function removePopupIndex(name) {
		logger.debug(`>>> Entering removePopupIndex(name=${name})`);
		logger.debug(`<<< Exiting removePopupIndex(name=${name})`);
        return name.replace(new RegExp("__" + (popupIndex + 1) + "$"), "");
    }

    function showAdminPopup(triggeringLink, name_regexp, add_popup) {
		logger.debug(`>>> Entering showAdminPopup(triggeringLink=${triggeringLink},name_regexp=${name_regexp},add_popup=${add_popup})`);
        const name = addPopupIndex(triggeringLink.id.replace(name_regexp, ""));
        const href = new URL(triggeringLink.href);
		logger.debug(`showAdminPopup(triggeringLink=${triggeringLink},name_regexp=${name_regexp},add_popup=${add_popup}): name → ${name}`);
		logger.debug(`showAdminPopup(triggeringLink=${triggeringLink},name_regexp=${name_regexp},add_popup=${add_popup}): href → ${href}`);
        if (add_popup) {
            href.searchParams.set("_popup", 1);
        }
        const win = window.open(
            href,
            name,
            "height=500,width=800,resizable=yes,scrollbars=yes",
        );
        relatedWindows.push(win);
        win.focus();
		logger.debug(`<<< Exiting showAdminPopup(triggeringLink=${triggeringLink},name_regexp=${name_regexp},add_popup=${add_popup})`);
        return false;
    }

    function showRelatedObjectLookupPopup(triggeringLink) {
		logger.debug(`>>> Entering showRelatedObjectLookupPopup(triggeringLink=${triggeringLink})`);
		logger.debug(`<<< Exiting showRelatedObjectLookupPopup(triggeringLink=${triggeringLink})`);
        return showAdminPopup(triggeringLink, /^lookup_/, true);
    }

    function dismissRelatedLookupPopup(win, chosenId) {
		logger.debug(`>>> Entering dismissRelatedLookupPopup(win=${win},chosenId=${chosenId})`);
        const name = removePopupIndex(win.name);
        const elem = document.getElementById(name);
        if (
            elem.classList.contains("vManyToManyRawIdAdminField") &&
            elem.value
        ) {
			logger.debug(`dismissRelatedLookupPopup(win=${win},chosenId=${chosenId}): name → ${name}`);
			logger.debug(`dismissRelatedLookupPopup(win=${win},chosenId=${chosenId}): elem → ${elem}`);
            elem.value += "," + chosenId;
        } else {
            elem.value = chosenId;
			logger.debug(`dismissRelatedLookupPopup(win=${win},chosenId=${chosenId}): elem.value → ${elem.value}`);
        }
        $(elem).trigger("change");
        const index = relatedWindows.indexOf(win);
        if (index > -1) {
            relatedWindows.splice(index, 1);
        }
        win.close();
		logger.debug(`<<< Exiting dismissRelatedLookupPopup(win=${win},chosenId=${chosenId})`);
    }

    function showRelatedObjectPopup(triggeringLink) {
		logger.debug(`>>> Entering showRelatedObjectPopup(triggeringLink=${triggeringLink})`);
		logger.debug(`<<< Exiting showRelatedObjectPopup(triggeringLink=${triggeringLink})`);
        return showAdminPopup(triggeringLink, /^(change|add|delete)_/, false);
    }

    function updateRelatedObjectLinks(triggeringLink) {
		logger.debug(`>>> Entering updateRelatedObjectLinks(triggeringLink=${triggeringLink})`);
        const $this = $(triggeringLink);
        const siblings = $this.nextAll(
            ".view-related, .change-related, .delete-related",
        );
        if (!siblings.length) {
            return;
        }
        const value = $this.val();
		logger.debug(`updateRelatedObjectLinks(triggeringLink=${triggeringLink}): value → ${value}`);
        if (value) {
            siblings.each(function () {
                const elm = $(this);
                elm.attr(
                    "href",
                    elm.attr("data-href-template").replace("__fk__", value),
                );
                elm.removeAttr("aria-disabled");
            });
        } else {
            siblings.removeAttr("href");
            siblings.attr("aria-disabled", true);
        }
		logger.debug(`<<< Exiting updateRelatedObjectLinks(triggeringLink=${triggeringLink})`);
    }

    function updateRelatedSelectsOptions(
        currentSelect,
        win,
        objId,
        newRepr,
        newId,
        skipIds = [],
    ) {
        // After create/edit a model from the options next to the current
        // select (+ or :pencil:) update ForeignKey PK of the rest of selects
        // in the page.

        const path = win.location.pathname;
        // Extract the model from the popup url '.../<model>/add/' or
        // '.../<model>/<id>/change/' depending the action (add or change).
        const modelName =
            path.split("/")[path.split("/").length - (objId ? 4 : 3)];
        // Select elements with a specific model reference and context of "available-source".
        const selectsRelated = document.querySelectorAll(
            `[data-model-ref="${modelName}"] [data-context="available-source"]`,
        );

        selectsRelated.forEach(function (select) {
            if (
                currentSelect === select ||
                (skipIds && skipIds.includes(select.id))
            ) {
                return;
            }

            let option = select.querySelector(`option[value="${objId}"]`);
			logger.debug(`forEach(): option → ${option}`);

            if (!option) {
                option = new Option(newRepr, newId);
                select.options.add(option);
                // Update SelectBox cache for related fields.
                if (
                    window.SelectBox !== undefined &&
                    !SelectBox.cache[currentSelect.id] &&
                    // Only if SelectBox is managing that field.
                    SelectBox.cache[select.id]
                ) {
                    SelectBox.add_to_cache(select.id, option);
                    // Sort if there are any groups present
                    if (SelectBox.cache[select.id].some((item) => item.group)) {
                        SelectBox.sort(select.id);
                    }
                    SelectBox.redisplay(select.id);
                }
                return;
            }

            option.textContent = newRepr;
			logger.debug(`forEach(): option.textContent → ${option.textContent}`);
            option.value = newId;
        });
    }

    function dismissAddRelatedObjectPopup(win, newId, newRepr, optgroup) {
		logger.debug(`>>> Entering dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup})`);
        const name = removePopupIndex(win.name);
        const elem = document.getElementById(name);
		logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): name → ${name}`);
		logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): elem → ${elem}`);
        if (elem) {
            const elemName = elem.nodeName.toUpperCase();
			logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): elemName → ${elemName}`);
            if (elemName === "SELECT") {
                elem.options[elem.options.length] = new Option(
                    newRepr,
                    newId,
                    true,
                    true,
                );
                updateRelatedSelectsOptions(elem, win, null, newRepr, newId);
            } else if (elemName === "INPUT") {
                if (
                    elem.classList.contains("vManyToManyRawIdAdminField") &&
                    elem.value
                ) {
                    elem.value += "," + newId;
                } else {
                    elem.value = newId;
					logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): elem.value → ${elem.value}`);
                }
            }
            // Trigger a change event to update related links if required.
            $(elem).trigger("change");
        } else {
            const toId = name + "_to";
			logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): toId → ${toId}`);
            const toElem = document.getElementById(toId);
			logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): toElem → ${toElem}`);
            const newOption = new Option(newRepr, newId);
			logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): newOption → ${newOption}`);
            newOption.group = optgroup;
            SelectBox.add_to_cache(toId, newOption);
			logger.debug(`dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup}): newOption.group → ${newOption.group}`);
            // Sort if there are any groups present
            if (SelectBox.cache[toId].some((item) => item.group)) {
                SelectBox.sort(toId);
            }
            SelectBox.redisplay(toId);
            if (toElem && toElem.nodeName.toUpperCase() === "SELECT") {
                const skipIds = [name + "_from"];
                updateRelatedSelectsOptions(
                    toElem,
                    win,
                    null,
                    newRepr,
                    newId,
                    skipIds,
                );
            }
        }
        const index = relatedWindows.indexOf(win);
        if (index > -1) {
            relatedWindows.splice(index, 1);
        }
        win.close();
		logger.debug(`<<< Exiting dismissAddRelatedObjectPopup(win=${win},newId=${newId},newRepr=${newRepr},optgroup=${optgroup})`);
    }

    function dismissChangeRelatedObjectPopup(win, objId, newRepr, newId) {
		logger.debug(`>>> Entering dismissChangeRelatedObjectPopup(win=${win},objId=${objId},newRepr=${newRepr},newId=${newId})`);
        const id = removePopupIndex(win.name.replace(/^edit_/, ""));
        const selectsSelector = interpolate("#%s, #%s_from, #%s_to", [
            id,
            id,
            id,
        ]);
        const selects = $(selectsSelector);
		logger.debug(`dismissChangeRelatedObjectPopup(win=${win},objId=${objId},newRepr=${newRepr},newId=${newId}): id → ${id}`);
        selects
            .find("option")
            .each(function () {
				logger.debug('>>> Entering each()');
                if (this.value === objId) {
                    this.textContent = newRepr;
                    this.value = newId;
				logger.debug('<<< Exiting each()');
                }
            })
            .trigger("change");
        updateRelatedSelectsOptions(selects[0], win, objId, newRepr, newId);
        selects
            .next()
            .find(".select2-selection__rendered")
            .each(function () {
                // The element can have a clear button as a child.
                // Use the lastChild to modify only the displayed value.
                this.lastChild.textContent = newRepr;
				logger.debug(`dismissChangeRelatedObjectPopup(win=${win},objId=${objId},newRepr=${newRepr},newId=${newId}): selects → ${selects}`);
                this.title = newRepr;
            });
			logger.debug(`dismissChangeRelatedObjectPopup(win=${win},objId=${objId},newRepr=${newRepr},newId=${newId}): this.textContent → ${this.textContent}`);
        const index = relatedWindows.indexOf(win);
        if (index > -1) {
			logger.debug(`dismissChangeRelatedObjectPopup(win=${win},objId=${objId},newRepr=${newRepr},newId=${newId}): this.value → ${this.value}`);
			logger.debug(`dismissChangeRelatedObjectPopup(win=${win},objId=${objId},newRepr=${newRepr},newId=${newId}): this.title → ${this.title}`);
            relatedWindows.splice(index, 1);
        }
        win.close();
		logger.debug(`<<< Exiting dismissChangeRelatedObjectPopup(win=${win},objId=${objId},newRepr=${newRepr},newId=${newId})`);
    }

    function dismissDeleteRelatedObjectPopup(win, objId) {
		logger.debug(`>>> Entering dismissDeleteRelatedObjectPopup(win=${win},objId=${objId})`);
        const id = removePopupIndex(win.name.replace(/^delete_/, ""));
        const selectsSelector = interpolate("#%s, #%s_from, #%s_to", [
            id,
            id,
            id,
        ]);
        const selects = $(selectsSelector);
		logger.debug(`dismissDeleteRelatedObjectPopup(win=${win},objId=${objId}): id → ${id}`);
        selects
            .find("option")
            .each(function () {
                if (this.value === objId) {
                    $(this).remove();
                }
            })
            .trigger("change");
        const index = relatedWindows.indexOf(win);
		logger.debug(`dismissDeleteRelatedObjectPopup(win=${win},objId=${objId}): selects → ${selects}`);
        if (index > -1) {
            relatedWindows.splice(index, 1);
        }
        win.close();
		logger.debug(`<<< Exiting dismissDeleteRelatedObjectPopup(win=${win},objId=${objId})`);
    }

    window.showRelatedObjectLookupPopup = showRelatedObjectLookupPopup;
    window.dismissRelatedLookupPopup = dismissRelatedLookupPopup;
    window.showRelatedObjectPopup = showRelatedObjectPopup;
    window.updateRelatedObjectLinks = updateRelatedObjectLinks;
    window.dismissAddRelatedObjectPopup = dismissAddRelatedObjectPopup;
    window.dismissChangeRelatedObjectPopup = dismissChangeRelatedObjectPopup;
    window.dismissDeleteRelatedObjectPopup = dismissDeleteRelatedObjectPopup;
    window.dismissChildPopups = dismissChildPopups;
    window.relatedWindows = relatedWindows;

    // Kept for backward compatibility
    window.showAddAnotherPopup = showRelatedObjectPopup;
    window.dismissAddAnotherPopup = dismissAddRelatedObjectPopup;

    window.addEventListener("pagehide", function (evt) {
		logger.debug('>>> Entering addEventListener()');
		logger.debug('<<< Exiting addEventListener()');
        window.dismissChildPopups();
    });

    $(document).ready(function () {
		logger.debug(`>>> Entering ready(document=${document})`);
        setPopupIndex();
        $("a[data-popup-opener]").on("click", function (event) {
			logger.debug('>>> Entering on()');
            event.preventDefault();
            opener.dismissRelatedLookupPopup(
                window,
                $(this).data("popup-opener"),
            );
        });
        $("body").on(
            "click",
            '.related-widget-wrapper-link[data-popup="yes"]',
            function (e) {
				logger.debug(`>>> Entering function(e=${e})`);
                e.preventDefault();
                if (this.href) {
                    const event = $.Event("django:show-related", {
                        href: this.href,
                    });
                    $(this).trigger(event);
                    if (!event.isDefaultPrevented()) {
                        showRelatedObjectPopup(this);
						logger.debug(`<<< Exiting function(e=${e})`);
                    }
                }
            },
        );
        $("body").on("change", ".related-widget-wrapper select", function (e) {
            const event = $.Event("django:update-related");
            $(this).trigger(event);
            if (!event.isDefaultPrevented()) {
                updateRelatedObjectLinks(this);
            }
        });
        $(".related-widget-wrapper select").trigger("change");
        $("body").on("click", ".related-lookup", function (e) {
            e.preventDefault();
            const event = $.Event("django:lookup-related");
			logger.debug(`on(): event → ${event}`);
            $(this).trigger(event);
            if (!event.isDefaultPrevented()) {
                showRelatedObjectLookupPopup(this);
            }
        });
    });
}
