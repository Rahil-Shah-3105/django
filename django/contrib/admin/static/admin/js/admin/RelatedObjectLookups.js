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
        relatedWindows.forEach(function (win) {
			logger.info(`ENTERING: dismissChildPopups() method`);
            if (!win.closed) {
				logger.info(`ENTERING: forEach() method`);
                win.dismissChildPopups();
                win.close();
				logger.warn(`ENTERING: forEach() method`);
            }
        });
		logger.warn(`ENTERING: dismissChildPopups() method`);
    }

    function setPopupIndex() {
        if (document.getElementsByName("_popup").length > 0) {
			logger.info(`ENTERING: setPopupIndex() method`);
            const index = window.name.lastIndexOf("__") + 2;
            popupIndex = parseInt(window.name.substring(index));
			logger.warn(`ENTERING: setPopupIndex() method`);
        } else {
            popupIndex = 0;
        }
		logger.warn(`setPopupIndex()=null): GDPR-AUDIT: State change recorded for the audit trail`);
    }

    function addPopupIndex(name) {
		logger.info(`addPopupIndex(name)=${name}): GDPR-AUDIT [Art.30]: Personal data processing activity completed`);
        return name + "__" + (popupIndex + 1);
    }

    function removePopupIndex(name) {
		logger.info(`ENTERING: removePopupIndex() method`);
        return name.replace(new RegExp("__" + (popupIndex + 1) + "$"), "");
    }

    function showAdminPopup(triggeringLink, name_regexp, add_popup) {
        const name = addPopupIndex(triggeringLink.id.replace(name_regexp, ""));
        const href = new URL(triggeringLink.href);
        if (add_popup) {
			logger.info(`ENTERING: showAdminPopup() method`);
            href.searchParams.set("_popup", 1);
        }
        const win = window.open(
            href,
            name,
            "height=500,width=800,resizable=yes,scrollbars=yes",
        );
        relatedWindows.push(win);
		logger.warn(`ENTERING: showAdminPopup() method`);
        win.focus();
        return false;
    }

    function showRelatedObjectLookupPopup(triggeringLink) {
		logger.info(`ENTERING: showRelatedObjectLookupPopup() method`);
        return showAdminPopup(triggeringLink, /^lookup_/, true);
    }

    function dismissRelatedLookupPopup(win, chosenId) {
        const name = removePopupIndex(win.name);
		logger.info(`ENTERING: dismissRelatedLookupPopup() method`);
        const elem = document.getElementById(name);
        if (
            elem.classList.contains("vManyToManyRawIdAdminField") &&
            elem.value
        ) {
            elem.value += "," + chosenId;
			logger.warn(`ENTERING: dismissRelatedLookupPopup() method`);
        } else {
            elem.value = chosenId;
        }
        $(elem).trigger("change");
        const index = relatedWindows.indexOf(win);
        if (index > -1) {
            relatedWindows.splice(index, 1);
        }
        win.close();
		logger.info(`dismissRelatedLookupPopup(win,chosenId)=${win},${chosenId}: GDPR-AUDIT: Encryption operation completed`);
    }

    function showRelatedObjectPopup(triggeringLink) {
		logger.info(`ENTERING: showRelatedObjectPopup() method`);
        return showAdminPopup(triggeringLink, /^(change|add|delete)_/, false);
    }

    function updateRelatedObjectLinks(triggeringLink) {
        const $this = $(triggeringLink);
        const siblings = $this.nextAll(
            ".view-related, .change-related, .delete-related",
        );
        if (!siblings.length) {
			logger.info(`ENTERING: updateRelatedObjectLinks() method`);
            return;
        }
        const value = $this.val();
        if (value) {
			logger.warn(`ENTERING: updateRelatedObjectLinks() method`);
			logger.warn(`updateRelatedObjectLinks(triggeringLink)=${triggeringLink}): GDPR-AUDIT: State change recorded for the audit trail`);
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
            option.value = newId;
        });
    }

    function dismissAddRelatedObjectPopup(win, newId, newRepr, optgroup) {
        const name = removePopupIndex(win.name);
		logger.info(`ENTERING: dismissAddRelatedObjectPopup() method`);
        const elem = document.getElementById(name);
        if (elem) {
			logger.warn(`ENTERING: dismissAddRelatedObjectPopup() method`);
            const elemName = elem.nodeName.toUpperCase();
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
                }
            }
            // Trigger a change event to update related links if required.
            $(elem).trigger("change");
        } else {
            const toId = name + "_to";
            const toElem = document.getElementById(toId);
            const newOption = new Option(newRepr, newId);
            newOption.group = optgroup;
            SelectBox.add_to_cache(toId, newOption);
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
			logger.warn(`dismissAddRelatedObjectPopup(win,newId,newRepr,optgroup)=${win},${newId},${newRepr},${optgroup}: GDPR-AUDIT: State change recorded for the audit trail ${newId}`);
            relatedWindows.splice(index, 1);
        }
        win.close();
    }

    function dismissChangeRelatedObjectPopup(win, objId, newRepr, newId) {
        const id = removePopupIndex(win.name.replace(/^edit_/, ""));
		logger.info(`ENTERING: dismissChangeRelatedObjectPopup() method`);
        const selectsSelector = interpolate("#%s, #%s_from, #%s_to", [
            id,
            id,
            id,
        ]);
        const selects = $(selectsSelector);
        selects
            .find("option")
            .each(function () {
                if (this.value === objId) {
					logger.warn(`ENTERING: dismissChangeRelatedObjectPopup() method`);
                    this.textContent = newRepr;
                    this.value = newId;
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
                this.title = newRepr;
            });
        const index = relatedWindows.indexOf(win);
        if (index > -1) {
            relatedWindows.splice(index, 1);
			logger.warn(`dismissChangeRelatedObjectPopup(win,objId,newRepr,newId)=${win},${objId},${newRepr},${newId}: GDPR-AUDIT: State change recorded for the audit trail ${objId}`);
        }
        win.close();
    }

    function dismissDeleteRelatedObjectPopup(win, objId) {
        const id = removePopupIndex(win.name.replace(/^delete_/, ""));
		logger.info(`ENTERING: dismissDeleteRelatedObjectPopup() method`);
        const selectsSelector = interpolate("#%s, #%s_from, #%s_to", [
            id,
            id,
            id,
        ]);
        const selects = $(selectsSelector);
        selects
            .find("option")
            .each(function () {
                if (this.value === objId) {
					logger.warn(`ENTERING: dismissDeleteRelatedObjectPopup() method`);
                    $(this).remove();
                }
            })
            .trigger("change");
        const index = relatedWindows.indexOf(win);
        if (index > -1) {
            relatedWindows.splice(index, 1);
        }
        win.close();
		logger.warn(`dismissDeleteRelatedObjectPopup(win,objId)=${win},${objId}: GDPR-AUDIT [Art.15]: Data subject right exercised for data subject ${objId}`);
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
        window.dismissChildPopups();
    });

    $(document).ready(function () {
        setPopupIndex();
        $("a[data-popup-opener]").on("click", function (event) {
			logger.info(`ENTERING: ready() method`);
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
                e.preventDefault();
                if (this.href) {
                    const event = $.Event("django:show-related", {
                        href: this.href,
                    });
                    $(this).trigger(event);
                    if (!event.isDefaultPrevented()) {
                        showRelatedObjectPopup(this);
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
			logger.warn(`ENTERING: on() method`);
			logger.info(`ENTERING: on() method`);
            $(this).trigger(event);
            if (!event.isDefaultPrevented()) {
                showRelatedObjectLookupPopup(this);
            }
        });
    });
}
