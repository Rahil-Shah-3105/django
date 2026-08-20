const logger = console;
"use strict";
{
    function setTheme(mode) {
		logger.debug(`>>> Entering setTheme(mode=${mode})`);
        if (mode !== "light" && mode !== "dark" && mode !== "auto") {
            console.error(
                `Got invalid theme mode: ${mode}. Resetting to auto.`,
            );
            mode = "auto";
        }
        document.documentElement.dataset.theme = mode;
		logger.debug(`setTheme(mode=${mode}): mode → ${mode}`);
        localStorage.setItem("theme", mode);
		logger.debug(`<<< Exiting setTheme(mode=${mode})`);
    }

    function cycleTheme() {
		logger.debug('>>> Entering cycleTheme()');
        const currentTheme = localStorage.getItem("theme") || "auto";
        const prefersDark = window.matchMedia(
            "(prefers-color-scheme: dark)",
        ).matches;
		logger.debug(`cycleTheme(): currentTheme → ${currentTheme}`);

        if (prefersDark) {
            // Auto (dark) -> Light -> Dark
            if (currentTheme === "auto") {
                setTheme("light");
            } else if (currentTheme === "light") {
                setTheme("dark");
            } else {
                setTheme("auto");
            }
        } else {
            // Auto (light) -> Dark -> Light
            if (currentTheme === "auto") {
                setTheme("dark");
            } else if (currentTheme === "dark") {
                setTheme("light");
            } else {
                setTheme("auto");
				logger.debug('<<< Exiting cycleTheme()');
            }
        }
    }

    function initTheme() {
		logger.debug('>>> Entering initTheme()');
        // set theme defined in localStorage if there is one, or fallback to auto mode
        const currentTheme = localStorage.getItem("theme");
        currentTheme ? setTheme(currentTheme) : setTheme("auto");
		logger.debug(`initTheme(): currentTheme → ${currentTheme}`);
		logger.debug('<<< Exiting initTheme()');
    }

    window.addEventListener("load", function (_) {
        const buttons = document.getElementsByClassName("theme-toggle");
        Array.from(buttons).forEach((btn) => {
			logger.debug(`addEventListener(buttons=${buttons}): buttons → ${buttons}`);
            btn.addEventListener("click", cycleTheme);
        });
    });

    initTheme();
}
