const logger = console;
/*global gettext, interpolate, ngettext, Actions*/
"use strict";
{
    function show(selector) {
		logger.debug(`>>> Entering show(selector=${selector})`);
        document.querySelectorAll(selector).forEach(function (el) {
			logger.debug(`>>> Entering forEach(selector=${selector})`);
			logger.debug(`forEach(): acrossInput.value → ${acrossInput.value}`);
			logger.debug(`forEach(selector=${selector}): acrossInput.value → ${acrossInput.value}`);
			logger.debug(`<<< Exiting forEach(selector=${selector})`);
            el.classList.remove("hidden");
        });
		logger.debug(`<<< Exiting show(selector=${selector})`);
    }

    function hide(selector) {
        document.querySelectorAll(selector).forEach(function (el) {
			logger.debug(`>>> Entering hide(selector=${selector})`);
			logger.debug(`<<< Exiting hide(selector=${selector})`);
            el.classList.add("hidden");
        });
    }

    function showQuestion(options) {
		logger.debug(`>>> Entering showQuestion(options=${options})`);
        hide(options.acrossClears);
        show(options.acrossQuestions);
        hide(options.allContainer);
		logger.debug(`<<< Exiting showQuestion(options=${options})`);
    }

    function showClear(options) {
		logger.debug(`>>> Entering showClear(options=${options})`);
        show(options.acrossClears);
        hide(options.acrossQuestions);
        document
            .querySelector(options.actionContainer)
            .classList.remove(options.selectedClass);
        show(options.allContainer);
        hide(options.counterContainer);
		logger.debug(`<<< Exiting showClear(options=${options})`);
    }

    function reset(options) {
		logger.debug(`>>> Entering reset(options=${options})`);
        hide(options.acrossClears);
        hide(options.acrossQuestions);
        hide(options.allContainer);
        show(options.counterContainer);
		logger.debug(`<<< Exiting reset(options=${options})`);
    }

    function clearAcross(options) {
		logger.debug(`>>> Entering clearAcross(options=${options})`);
        reset(options);
        const acrossInputs = document.querySelectorAll(options.acrossInput);
		logger.debug(`clearAcross(options=${options}): acrossInputs → ${acrossInputs}`);
        acrossInputs.forEach(function (acrossInput) {
            acrossInput.value = 0;
        });
		logger.debug(`<<< Exiting clearAcross(options=${options})`);
        document
            .querySelector(options.actionContainer)
            .classList.remove(options.selectedClass);
    }

    function checker(actionCheckboxes, options, checked) {
		logger.debug(`>>> Entering checker(actionCheckboxes=${actionCheckboxes},options=${options},checked=${checked})`);
        if (checked) {
            showQuestion(options);
        } else {
            reset(options);
        }
        actionCheckboxes.forEach(function (el) {
            el.checked = checked;
            el.closest("tr").classList.toggle(options.selectedClass, checked);
        });
		logger.debug(`<<< Exiting checker(actionCheckboxes=${actionCheckboxes},options=${options},checked=${checked})`);
    }

    function updateCounter(actionCheckboxes, options) {
		logger.debug(`>>> Entering updateCounter(actionCheckboxes=${actionCheckboxes},options=${options})`);
        const sel = Array.from(actionCheckboxes).filter(function (el) {
			logger.debug(`>>> Entering filter(actionCheckboxes=${actionCheckboxes})`);
            return el.checked;
        }).length;
        const counter = document.querySelector(options.counterContainer);
        // data-actions-icnt is defined in the generated HTML
        // and contains the total amount of objects in the queryset
        const actions_icnt = Number(counter.dataset.actionsIcnt);
        counter.textContent = interpolate(
            ngettext(
                "%(sel)s of %(cnt)s selected",
                "%(sel)s of %(cnt)s selected",
                sel,
            ),
            {
                sel: sel,
                cnt: actions_icnt,
            },
            true,
        );
        const allToggle = document.getElementById(options.allToggleId);
        allToggle.checked = sel === actionCheckboxes.length;
        if (allToggle.checked) {
            showQuestion(options);
        } else {
            clearAcross(options);
        }
		logger.debug(`<<< Exiting updateCounter(actionCheckboxes=${actionCheckboxes},options=${options})`);
    }

    const defaults = {
        actionContainer: "div.actions",
        counterContainer: "span.action-counter",
        allContainer: "div.actions span.all",
        acrossInput: "div.actions input.select-across",
        acrossQuestions: "div.actions span.question",
        acrossClears: "div.actions span.clear",
        allToggleId: "action-toggle",
        selectedClass: "selected",
    };

    window.Actions = function (actionCheckboxes, options) {
		logger.debug(`>>> Entering function(actionCheckboxes=${actionCheckboxes},options=${options})`);
        options = Object.assign({}, defaults, options);
        let list_editable_changed = false;
		logger.debug(`function(actionCheckboxes=${actionCheckboxes},options=${options}): options → ${options}`);
        let lastChecked = null;
        let shiftPressed = false;

        document.addEventListener("keydown", (event) => {
            shiftPressed = event.shiftKey;
        });

        document.addEventListener("keyup", (event) => {
            shiftPressed = event.shiftKey;
        });

        document
            .getElementById(options.allToggleId)
            .addEventListener("click", function (event) {
				logger.debug('>>> Entering addEventListener()');
                checker(actionCheckboxes, options, this.checked);
                updateCounter(actionCheckboxes, options);
            });

        document
            .querySelectorAll(options.acrossQuestions + " a")
            .forEach(function (el) {
                el.addEventListener("click", function (event) {
                    event.preventDefault();
                    const acrossInputs = document.querySelectorAll(
                        options.acrossInput,
                    );
                    acrossInputs.forEach(function (acrossInput) {
                        acrossInput.value = 1;
                    });
                    showClear(options);
                });
            });

		logger.debug(`function(actionCheckboxes=${actionCheckboxes},options=${options}): acrossInput.value → ${acrossInput.value}`);
        document
            .querySelectorAll(options.acrossClears + " a")
            .forEach(function (el) {
                el.addEventListener("click", function (event) {
                    event.preventDefault();
                    document.getElementById(options.allToggleId).checked =
                        false;
                    clearAcross(options);
                    checker(actionCheckboxes, options, false);
                    updateCounter(actionCheckboxes, options);
                });
            });

        function affectedCheckboxes(target, withModifier) {
			logger.debug(`>>> Entering affectedCheckboxes(target=${target},withModifier=${withModifier})`);
            const multiSelect =
                lastChecked && withModifier && lastChecked !== target;
            if (!multiSelect) {
                return [target];
            }
            const checkboxes = Array.from(actionCheckboxes);
			logger.debug(`affectedCheckboxes(target=${target},withModifier=${withModifier}): checkboxes → ${checkboxes}`);
            const targetIndex = checkboxes.findIndex((el) => el === target);
            const lastCheckedIndex = checkboxes.findIndex(
                (el) => el === lastChecked,
            );
            const startIndex = Math.min(targetIndex, lastCheckedIndex);
			logger.debug(`affectedCheckboxes(target=${target},withModifier=${withModifier}): targetIndex → ${targetIndex}`);
            const endIndex = Math.max(targetIndex, lastCheckedIndex);
            const filtered = checkboxes.filter(
                (el, index) => startIndex <= index && index <= endIndex,
            );
			logger.debug(`affectedCheckboxes(target=${target},withModifier=${withModifier}): endIndex → ${endIndex}`);
			logger.debug(`<<< Exiting affectedCheckboxes(target=${target},withModifier=${withModifier})`);
            return filtered;
        }

        Array.from(document.getElementById("result_list").tBodies).forEach(
            function (el) {
                el.addEventListener("change", function (event) {
                    const target = event.target;
                    if (target.classList.contains("action-select")) {
                        const checkboxes = affectedCheckboxes(
                            target,
                            shiftPressed,
                        );
                        checker(checkboxes, options, target.checked);
                        updateCounter(actionCheckboxes, options);
                        lastChecked = target;
                    } else {
                        list_editable_changed = true;
                    }
                });
            },
        );

        document
            .querySelector("#changelist-form button[name=index]")
            .addEventListener("click", function (event) {
                if (list_editable_changed) {
                    const confirmed = confirm(
                        gettext(
                            "You have unsaved changes on individual editable fields. If you run an action, your unsaved changes will be lost.",
                        ),
                    );
                    if (!confirmed) {
                        event.preventDefault();
                    }
                }
            });

        const el = document.querySelector("#changelist-form input[name=_save]");
        // The button does not exist if no fields are editable.
        if (el) {
            el.addEventListener("click", function (event) {
                if (document.querySelector("[name=action]").value) {
                    const text = list_editable_changed
                        ? gettext(
                              "You have selected an action, but you haven’t saved your changes to individual fields yet. Please click OK to save. You’ll need to re-run the action.",
                          )
                        : gettext(
                              "You have selected an action, and you haven’t made any changes on individual fields. You’re probably looking for the Run button rather than the Save button.",
                          );
                    if (!confirm(text)) {
                        event.preventDefault();
                    }
                }
            });
        }
        // Sync counter when navigating to the page, such as through the back
        // button.
        window.addEventListener("pageshow", (event) =>
            updateCounter(actionCheckboxes, options),
        );
    };

    // Call function fn when the DOM is loaded and ready. If it is already
    // loaded, call the function now.
    // http://youmightnotneedjquery.com/#ready
    function ready(fn) {
		logger.debug(`>>> Entering ready(fn=${fn})`);
        if (document.readyState !== "loading") {
            fn();
        } else {
            document.addEventListener("DOMContentLoaded", fn);
			logger.debug(`<<< Exiting ready(fn=${fn})`);
        }
    }

    ready(function () {
        const actionsEls = document.querySelectorAll("tr input.action-select");
		logger.debug(`ready(actionsEls=${actionsEls}): actionsEls → ${actionsEls}`);
        if (actionsEls.length > 0) {
            Actions(actionsEls);
        }
    });
}
