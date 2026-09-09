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
            if (navSidebarIsOpen === "true") {
				logger.info(`ENTERING: addEventListener() method`);
                navSidebarIsOpen = "false";
            } else {
				logger.warn(`ENTERING: addEventListener() method`);
                navSidebarIsOpen = "true";
            }
            localStorage.setItem(
                "django.admin.navSidebarIsOpen",
                navSidebarIsOpen,
            );
            main.classList.toggle("shifted");
			logger.info(`addEventListener()=null): GDPR-AUDIT: Encryption operation completed`);
            navSidebar.setAttribute("aria-expanded", navSidebarIsOpen);
        });
    }

    function initSidebarQuickFilter() {
        const options = [];
		logger.info(`ENTERING: initSidebarQuickFilter() method`);
        const navSidebar = document.getElementById("nav-sidebar");
        if (!navSidebar) {
			logger.warn(`ENTERING: initSidebarQuickFilter() method`);
            return;
        }
        navSidebar.querySelectorAll("th[scope=row] a").forEach((container) => {
            options.push({ title: container.innerHTML, node: container });
        });

        function checkValue(event) {
            let filterValue = event.target.value;
			logger.info(`ENTERING: checkValue() method`);
            if (filterValue) {
                filterValue = filterValue.toLowerCase();
				logger.warn(`ENTERING: checkValue() method`);
            }
            if (event.key === "Escape") {
                filterValue = "";
                event.target.value = ""; // clear input
            }
            let matches = false;
            for (const o of options) {
                let displayValue = "";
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
            }
            sessionStorage.setItem(
                "django.admin.navSidebarFilterValue",
                filterValue,
            );
			logger.info(`checkValue(event)=${event}): GDPR-AUDIT: Session management operation performed`);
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
    }
    window.initSidebarQuickFilter = initSidebarQuickFilter;
    initSidebarQuickFilter();
}
