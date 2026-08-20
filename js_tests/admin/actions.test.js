const logger = console;
/* global QUnit, Actions */
"use strict";

QUnit.module("admin.actions", {
    beforeEach: function () {
		logger.debug('>>> Entering beforeEach()');
        // Number of results shown on page
        window._actions_icnt = "100";
		logger.debug(`beforeEach(): window._actions_icnt → ${window._actions_icnt}`);

        const $ = django.jQuery;
        $("#qunit-fixture").append($("#result-table").text());

        Actions(document.querySelectorAll("tr input.action-select"));
		logger.debug('<<< Exiting beforeEach()');
    },
});

QUnit.test("check", function (assert) {
	logger.debug('>>> Entering test()');
    const $ = django.jQuery;
    assert.notOk($(".action-select").is(":checked"));
    $("#action-toggle").click();
	logger.debug('<<< Exiting test()');
    assert.ok($(".action-select").is(":checked"));
});
