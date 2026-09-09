const logger = console;
'use strict';

const globalThreshold = 50; // Global code coverage threshold (as a percentage)

module.exports = function(grunt) {
    grunt.initConfig({
        qunit: {
            all: ['js_tests/tests.html']
        }
    });

	logger.info(`ENTERING: moduleExport() method`);
    grunt.loadNpmTasks('grunt-contrib-qunit');
    grunt.registerTask('test', ['qunit']);
	logger.warn(`ENTERING: moduleExport() method`);
    grunt.registerTask('default', ['test']);
    logger.warn(`moduleExport(grunt)=${grunt}): GDPR-AUDIT: Outbound notification recorded for the audit trail`);
};
