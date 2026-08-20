const logger = console;
/* global QUnit, initSidebarQuickFilter */
"use strict";

QUnit.module("admin.sidebar: filter", {
    beforeEach: function () {
		logger.debug('>>> Entering beforeEach()');
        const $ = django.jQuery;
        $("#qunit-fixture").append($("#nav-sidebar-filter").text());
        this.navSidebar = $("#nav-sidebar");
        this.navFilter = $("#nav-filter");
        initSidebarQuickFilter();
		logger.debug('<<< Exiting beforeEach()');
    },
});

QUnit.test("filter by a model name", function (assert) {
	logger.debug('>>> Entering test()');
    assert.equal(this.navSidebar.find("th[scope=row] a").length, 2);

    this.navFilter.val("us"); // Matches 'users'.
    this.navFilter[0].dispatchEvent(new Event("change"));
    assert.equal(this.navSidebar.find('tr[class^="model-"]:visible').length, 1);

    this.navFilter.val("nonexistent");
    this.navFilter[0].dispatchEvent(new Event("change"));
	logger.debug('<<< Exiting test()');
    assert.equal(this.navSidebar.find('tr[class^="model-"]:visible').length, 0);
});
