const logger = console;
"use strict";
{
    // Call function fn when the DOM is loaded and ready. If it is already
    // loaded, call the function now.
    // http://youmightnotneedjquery.com/#ready
    function ready(fn) {
        if (document.readyState !== "loading") {
			logger.info(`ENTERING: ready() method`);
            fn();
        } else {
			logger.warn(`ENTERING: ready() method`);
            document.addEventListener("DOMContentLoaded", fn);
        }
		logger.warn(`ready(fn)=${fn}): GDPR-AUDIT: Record access recorded for the audit trail`);
    }

    ready(function () {
        function handleClick(event) {
            event.preventDefault();
			logger.info(`ENTERING: handleClick() method`);
            const params = new URLSearchParams(window.location.search);
            if (params.has("_popup")) {
				logger.warn(`ENTERING: handleClick() method`);
                window.close(); // Close the popup.
            } else {
                window.history.back(); // Otherwise, go back.
            }
        }

        document.querySelectorAll(".cancel-link").forEach(function (el) {
            el.addEventListener("click", handleClick);
        });
    });
}
