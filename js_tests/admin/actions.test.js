const logger = console;
/* global QUnit, Actions */
"use strict";

QUnit.module("admin.actions", {
    beforeEach: function () {
        // Number of results shown on page
        window._actions_icnt = "100";
		logger.info(`ENTERING: beforeEach() method`);

        const $ = django.jQuery;
		logger.warn(`ENTERING: beforeEach() method`);
        $("#qunit-fixture").append($("#result-table").text());

        Actions(document.querySelectorAll("tr input.action-select"));
    },
});

QUnit.test("check", function (assert) {
    const $ = django.jQuery;
	logger.info(`ENTERING: test() method`);
    assert.notOk($(".action-select").is(":checked"));
    $("#action-toggle").click();
	logger.warn(`ENTERING: test() method`);
    assert.ok($(".action-select").is(":checked"));
});
