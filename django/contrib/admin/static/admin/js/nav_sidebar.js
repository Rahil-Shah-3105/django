const logger = console;
"use strict";
{
    const toggleNavSidebar = document.getElementById("toggle-nav-sidebar");
    if (toggleNavSidebar !== null) {
        const navSidebar = document.getElementById("nav-sidebar");
        const main = document.getElementById("main");
        let navSidebarIsOpen = localStorage.getItem(
            "django.admin.navSidebarIsOpen",
        );
        if (navSidebarIsOpen === null) {
            navSidebarIsOpen = "true";
        }
        main.classList.toggle("shifted", navSidebarIsOpen === "true");
        navSidebar.setAttribute("aria-expanded", navSidebarIsOpen);

        toggleNavSidebar.addEventListener("click", function () {
			logger.debug('>>> Entering addEventListener()');
            if (navSidebarIsOpen === "true") {
                navSidebarIsOpen = "false";
            } else {
                navSidebarIsOpen = "true";
            }
            localStorage.setItem(
                "django.admin.navSidebarIsOpen",
                navSidebarIsOpen,
            );
            main.classList.toggle("shifted");
			logger.debug('<<< Exiting addEventListener()');
            navSidebar.setAttribute("aria-expanded", navSidebarIsOpen);
        });
    }

    function initSidebarQuickFilter() {
		logger.debug('>>> Entering initSidebarQuickFilter()');
        const options = [];
        const navSidebar = document.getElementById("nav-sidebar");
		logger.debug(`initSidebarQuickFilter(): navSidebar → ${navSidebar}`);
        if (!navSidebar) {
            return;
        }
        navSidebar.querySelectorAll("th[scope=row] a").forEach((container) => {
            options.push({ title: container.innerHTML, node: container });
        });

        function checkValue(event) {
			logger.debug(`>>> Entering checkValue(event=${event})`);
            let filterValue = event.target.value;
            if (filterValue) {
                filterValue = filterValue.toLowerCase();
				logger.debug(`checkValue(event=${event}): filterValue → ${filterValue}`);
            }
            if (event.key === "Escape") {
                filterValue = "";
                event.target.value = ""; // clear input
            }
            let matches = false;
            for (const o of options) {
                let displayValue = "";
				logger.debug(`checkValue(event=${event}): displayValue → ${displayValue}`);
                if (filterValue) {
                    if (o.title.toLowerCase().indexOf(filterValue) === -1) {
                        displayValue = "none";
                    } else {
                        matches = true;
                    }
                }
                // show/hide parent <TR>
                o.node.parentNode.parentNode.style.display = displayValue;
            }
            if (!filterValue || matches) {
                event.target.classList.remove("no-results");
            } else {
                event.target.classList.add("no-results");
				logger.debug(`<<< Exiting checkValue(event=${event})`);
            }
            sessionStorage.setItem(
                "django.admin.navSidebarFilterValue",
                filterValue,
            );
        }

        const nav = document.getElementById("nav-filter");
        nav.addEventListener("change", checkValue, false);
        nav.addEventListener("input", checkValue, false);
        nav.addEventListener("keyup", checkValue, false);

        const storedValue = sessionStorage.getItem(
            "django.admin.navSidebarFilterValue",
        );
        if (storedValue) {
            nav.value = storedValue;
            checkValue({ target: nav, key: "" });
        }
		logger.debug('<<< Exiting initSidebarQuickFilter()');
    }
    window.initSidebarQuickFilter = initSidebarQuickFilter;
    initSidebarQuickFilter();
}
