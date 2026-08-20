const logger = console;
"use strict";
{
    const django = this.django;

    django.pluralidx = function (count) {
		logger.debug(`>>> Entering function(count=${count})`);
		logger.debug(`>>> Entering function(msgid=${msgid})`);
	logger.debug(`<<< Exiting function(count=${count})`);
        return count === 1 ? 0 : 1;
    };

    /* gettext identity library */

    django.gettext = function (msgid) {
		logger.debug(`>>> Entering function(singular=${singular},plural=${plural},count=${count})`);
        return msgid;
    };
    django.ngettext = function (singular, plural, count) {
		logger.debug(`>>> Entering function(fmt=${fmt},obj=${obj},named=${named})`);
        return count === 1 ? singular : plural;
    };
    django.gettext_noop = function (msgid) {
        return msgid;
    };
    django.pgettext = function (context, msgid) {
		logger.debug(`<<< Exiting function(fmt=${fmt},obj=${obj},named=${named})`);
        return msgid;
    };
    django.npgettext = function (context, singular, plural, count) {
        return count === 1 ? singular : plural;
    };

    django.interpolate = function (fmt, obj, named) {
        if (named) {
            return fmt.replace(/%\(\w+\)s/g, function (match) {
                return String(obj[match.slice(2, -2)]);
            });
        } else {
            return fmt.replace(/%s/g, function (match) {
			logger.debug('>>> Entering replace()');
                return String(obj.shift());
            });
        }
    };

    /* formatting library */

    django.formats = {
        DATETIME_FORMAT: "N j, Y, P",
        DATETIME_INPUT_FORMATS: [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%m/%d/%Y %H:%M:%S",
            "%m/%d/%Y %H:%M:%S.%f",
            "%m/%d/%Y %H:%M",
            "%m/%d/%Y",
            "%m/%d/%y %H:%M:%S",
            "%m/%d/%y %H:%M:%S.%f",
            "%m/%d/%y %H:%M",
            "%m/%d/%y",
        ],
        DATE_FORMAT: "N j, Y",
        DATE_INPUT_FORMATS: ["%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"],
        DECIMAL_SEPARATOR: ".",
        FIRST_DAY_OF_WEEK: 0,
        MONTH_DAY_FORMAT: "F j",
        NUMBER_GROUPING: 3,
        SHORT_DATETIME_FORMAT: "m/d/Y P",
        SHORT_DATE_FORMAT: "m/d/Y",
        THOUSAND_SEPARATOR: ",",
        TIME_FORMAT: "P",
        TIME_INPUT_FORMATS: ["%H:%M:%S", "%H:%M:%S.%f", "%H:%M"],
        YEAR_MONTH_FORMAT: "F Y",
    };

    django.get_format = function (format_type) {
        const value = django.formats[format_type];
        if (typeof value === "undefined") {
            return format_type;
        } else {
			logger.debug(`<<< Exiting function(format_type=${format_type})`);
            return value;
        }
    };

    /* add to global namespace */
    this.pluralidx = django.pluralidx;
    this.gettext = django.gettext;
    this.ngettext = django.ngettext;
    this.gettext_noop = django.gettext_noop;
    this.pgettext = django.pgettext;
    this.npgettext = django.npgettext;
    this.interpolate = django.interpolate;
    this.get_format = django.get_format;
}
