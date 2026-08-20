const logger = console;
"use strict";
{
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
        function handleClick(event) {
			logger.debug(`>>> Entering handleClick(event=${event})`);
            event.preventDefault();
            const params = new URLSearchParams(window.location.search);
            if (params.has("_popup")) {
                window.close(); // Close the popup.
            } else {
                window.history.back(); // Otherwise, go back.
				logger.debug(`<<< Exiting handleClick(event=${event})`);
            }
        }

        document.querySelectorAll(".cancel-link").forEach(function (el) {
			logger.debug('>>> Entering forEach()');
            el.addEventListener("click", handleClick);
        });
    });
}
