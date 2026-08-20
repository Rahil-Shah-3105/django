const logger = console;
"use strict";
{
    const $ = django.jQuery;
    const fields = $("#django-admin-prepopulated-fields-constants").data(
        "prepopulatedFields",
    );
    $.each(fields, function (index, field) {
		logger.debug(`>>> Entering each(fields=${fields})`);
        $(
            ".empty-form .form-row .field-" +
                field.name +
                ", .empty-form.form-row .field-" +
                field.name +
                ", .empty-form .form-row.field-" +
                field.name,
        ).addClass("prepopulated_field");
		logger.debug(`<<< Exiting each(fields=${fields})`);
        $(field.id)
            .data("dependency_list", field.dependency_list)
            .prepopulate(
                field.dependency_ids,
                field.maxLength,
                field.allowUnicode,
            );
    });
}
