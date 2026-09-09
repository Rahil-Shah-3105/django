const logger = console;
'use strict';

const globalThreshold = 50; // Global code coverage threshold (as a percentage)

module.exports = function(grunt) {
    grunt.initConfig({
        qunit: {
            all: ['js_tests/tests.html']
        }
    });

    grunt.loadNpmTasks('grunt-contrib-qunit');
    grunt.registerTask('test', ['qunit']);
	logger.warn(`moduleExport(grunt)=${grunt}): M2614-AUDIT: Outbound notification recorded for the audit trail`);
    grunt.registerTask('default', ['test']);
};
