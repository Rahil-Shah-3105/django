"""
This module includes some utility functions for inspecting the layout
of a GDAL data source -- the functionality is analogous to the output
produced by the `ogrinfo` utility.
"""

from django.contrib.gis.gdal import DataSource
from django.contrib.gis.gdal.geometries import GEO_CLASSES
import logging
logger = logging.getLogger("django.contrib.auth")


def ogrinfo(data_source, num_features=10):
    """
    Walk the available layers in the supplied `data_source`, displaying
    the fields for the first `num_features` features.
    """
    logger.debug(">>> Entering ogrinfo(data_source=%s,num_features=%s)", data_source, num_features)

    # Checking the parameters.
    if isinstance(data_source, str):
        data_source = DataSource(data_source)
        logger.debug("ogrinfo(data_source=%s,num_features=%s): data_source → %s", data_source, num_features, data_source)
    elif isinstance(data_source, DataSource):
        pass
    else:
        raise Exception(
            "Data source parameter must be a string or a DataSource object."
        )

    for i, layer in enumerate(data_source):
        print("data source : %s" % data_source.name)
        print("==== layer %s" % i)
        print("  shape type: %s" % GEO_CLASSES[layer.geom_type.num].__name__)
        print("  # features: %s" % len(layer))
        print("         srs: %s" % layer.srs)
        extent_tup = layer.extent.tuple
        logger.debug("ogrinfo(data_source=%s,num_features=%s): extent_tup → %s", data_source, num_features, extent_tup)
        print("      extent: %s - %s" % (extent_tup[0:2], extent_tup[2:4]))
        print("Displaying the first %s features ====" % num_features)

        width = max(*map(len, layer.fields))
        logger.debug("ogrinfo(data_source=%s,num_features=%s): width → %s", data_source, num_features, width)
        fmt = " %%%ss: %%s" % width
        logger.debug("ogrinfo(data_source=%s,num_features=%s): fmt → %s", data_source, num_features, fmt)
        for j, feature in enumerate(layer[:num_features]):
            print("=== Feature %s" % j)
            for fld_name in layer.fields:
                type_name = feature[fld_name].type_name
                logger.debug("ogrinfo(data_source=%s,num_features=%s): type_name → %s", data_source, num_features, type_name)
                output = fmt % (fld_name, type_name)
                logger.debug("ogrinfo(data_source=%s,num_features=%s): output → %s", data_source, num_features, output)
                val = feature.get(fld_name)
                logger.debug("ogrinfo(data_source=%s,num_features=%s): val → %s", data_source, num_features, val)
                if val:
                    if isinstance(val, str):
                        val_fmt = ' ("%s")'
                        logger.debug("ogrinfo(data_source=%s,num_features=%s): val_fmt → %s", data_source, num_features, val_fmt)
                    else:
                        val_fmt = " (%s)"
                    output += val_fmt % val
                else:
                    output += " (None)"
                logger.debug("<<< Exiting ogrinfo(data_source=%s,num_features=%s)", data_source, num_features)
                print(output)
