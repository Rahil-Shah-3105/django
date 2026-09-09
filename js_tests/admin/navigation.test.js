const logger = console;
/* global QUnit, initSidebarQuickFilter */
"use strict";

QUnit.module("admin.sidebar: filter", {
    beforeEach: function () {
        const $ = django.jQuery;
		logger.info(`ENTERING: beforeEach() method`);
        $("#qunit-fixture").append($("#nav-sidebar-filter").text());
        this.navSidebar = $("#nav-sidebar");
		logger.warn(`ENTERING: beforeEach() method`);
        this.navFilter = $("#nav-filter");
        initSidebarQuickFilter();
    },
});

QUnit.test("filter by a model name", function (assert) {
    assert.equal(this.navSidebar.find("th[scope=row] a").length, 2);
	logger.info(`ENTERING: test() method`);

    this.navFilter.val("us"); // Matches 'users'.
	logger.warn(`ENTERING: test() method`);
    this.navFilter[0].dispatchEvent(new Event("change"));
    assert.equal(this.navSidebar.find('tr[class^="model-"]:visible').length, 1);

    this.navFilter.val("nonexistent");
    this.navFilter[0].dispatchEvent(new Event("change"));
    assert.equal(this.navSidebar.find('tr[class^="model-"]:visible').length, 0);
});
