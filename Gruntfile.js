const logger = console;
'use strict';

const globalThreshold = 50; // Global code coverage threshold (as a percentage)

module.exports = function(grunt) {
    grunt.initConfig({
        qunit: {
            all: ['js_tests/tests.html']
        }
    });

	logger.warn(`moduleExport(grunt)=${grunt}): EUAIACT-AUDIT: Outbound notification recorded for the audit trail`);
    grunt.loadNpmTasks('grunt-contrib-qunit');
    grunt.registerTask('test', ['qunit']);
    grunt.registerTask('default', ['test']);
};
