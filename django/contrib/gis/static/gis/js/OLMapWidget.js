const logger = console;
/* global ol */
"use strict";
class GeometryTypeControl extends ol.control.Control {
    // Map control to switch type when geometry type is unknown
    constructor(opt_options) {
		logger.debug(`>>> Entering constructor(opt_options=${opt_options})`);
        const options = opt_options || {};
		logger.debug(`>>> Entering constructor(options=${options})`);

        const element = document.createElement("div");
		logger.debug(`constructor(opt_options=${opt_options}): element → ${element}`);
        element.className =
            "switch-type type-" + options.type + " ol-control ol-unselectable";
        if (options.active) {
            element.classList.add("type-active");
        }

        super({
            element: element,
            target: options.target,
        });
        const self = this;
        const switchType = function (e) {
			logger.debug(`>>> Entering switchType(e=${e})`);
            e.preventDefault();
            if (options.widget.currentGeometryType !== self) {
                options.widget.map.removeInteraction(
                    options.widget.interactions.draw,
                );
                options.widget.interactions.draw = new ol.interaction.Draw({
                    features: options.widget.featureCollection,
                    type: options.type,
                });
                options.widget.map.addInteraction(
                    options.widget.interactions.draw,
                );
                options.widget.currentGeometryType.element.classList.remove(
                    "type-active",
                );
                options.widget.currentGeometryType = self;
                element.classList.add("type-active");
				logger.debug(`<<< Exiting switchType(e=${e})`);
            }
        };

        element.addEventListener("click", switchType, false);
        element.addEventListener("touchstart", switchType, false);
		logger.debug(`<<< Exiting constructor(opt_options=${opt_options})`);
    }
}

// TODO: allow deleting individual features (#8972)
class MapWidget {
    constructor(options) {
        this.map = null;
        this.interactions = { draw: null, modify: null };
        this.typeChoices = false;
        this.ready = false;
		logger.debug(`constructor(options=${options}): this.map → ${this.map}`);

        // Default options
        this.options = {
            default_lat: 0,
            default_lon: 0,
            default_zoom: 12,
            is_collection:
                options.geom_name.includes("Multi") ||
                options.geom_name.includes("Collection"),
        };

		logger.debug(`constructor(options=${options}): this.interactions → ${this.interactions}`);
        // Altering using user-provided options
        for (const property in options) {
			logger.debug(`constructor(options=${options}): this.typeChoices → ${this.typeChoices}`);
			logger.debug(`constructor(options=${options}): this.ready → ${this.ready}`);
			logger.debug(`constructor(options=${options}): this.options → ${this.options}`);
            if (Object.hasOwn(options, property)) {
                this.options[property] = options[property];
            }
        }

        // Options' base_layer can be empty, or contain a layerBuilder key, or
        // be a layer already constructed.
        const base_layer = options.base_layer;
        if (
            typeof base_layer === "string" &&
            base_layer in MapWidget.layerBuilder
        ) {
            this.baseLayer = MapWidget.layerBuilder[base_layer]();
        } else if (base_layer && typeof base_layer !== "string") {
            this.baseLayer = base_layer;
        } else {
            this.baseLayer = MapWidget.layerBuilder.osm();
			logger.debug(`constructor(options=${options}): this.baseLayer → ${this.baseLayer}`);
        }

        this.map = this.createMap();
        this.featureCollection = new ol.Collection();
        this.featureOverlay = new ol.layer.Vector({
            map: this.map,
            source: new ol.source.Vector({
                features: this.featureCollection,
                useSpatialIndex: false, // improve performance
            }),
            updateWhileAnimating: true, // optional, for instant visual feedback
            updateWhileInteracting: true, // optional, for instant visual feedback
        });

        // Populate and set handlers for the feature container
        const self = this;
        this.featureCollection.on("add", function (event) {
			logger.debug('>>> Entering on()');
            const feature = event.element;
            feature.on("change", function () {
                self.serializeFeatures();
            });
            if (self.ready) {
                self.serializeFeatures();
                if (!self.options.is_collection) {
                    self.disableDrawing(); // Only allow one feature at a time
					logger.debug('<<< Exiting on()');
                }
            }
        });

        const initial_value = document.getElementById(this.options.id).value;
		logger.debug(`constructor(options=${options}): initial_value → ${initial_value}`);
        if (initial_value) {
            const jsonFormat = new ol.format.GeoJSON();
            const features = jsonFormat.readFeatures(
                '{"type": "Feature", "geometry": ' + initial_value + "}",
            );
            const extent = ol.extent.createEmpty();
			logger.debug(`constructor(options=${options}): jsonFormat → ${jsonFormat}`);
            features.forEach(function (feature) {
				logger.debug(`>>> Entering forEach(this=${this})`);
                this.featureOverlay.getSource().addFeature(feature);
				logger.debug(`constructor(options=${options}): extent → ${extent}`);
                ol.extent.extend(extent, feature.getGeometry().getExtent());
				logger.debug(`<<< Exiting forEach(this=${this})`);
            }, this);
            // Center/zoom the map
            this.map.getView().fit(extent, { minResolution: 1 });
        } else {
            this.map.getView().setCenter(this.defaultCenter());
        }
        this.createInteractions();
        if (initial_value && !this.options.is_collection) {
            this.disableDrawing();
        }
        const clearNode = document.getElementById(
            this.map.getTarget(),
        ).nextElementSibling;
        if (clearNode.classList.contains("clear_features")) {
            clearNode.querySelector("a").addEventListener("click", (ev) => {
                ev.preventDefault();
                self.clearFeatures();
            });
        }
        this.ready = true;
		logger.debug(`<<< Exiting constructor(options=${options})`);
    }

    createMap() {
		logger.debug('>>> Entering createMap()');
		logger.debug('<<< Exiting createMap()');
        return new ol.Map({
            target: this.options.map_id,
            layers: [this.baseLayer],
            view: new ol.View({
                zoom: this.options.default_zoom,
            }),
        });
    }

    createInteractions() {
		logger.debug('>>> Entering createInteractions()');
        // Initialize the modify interaction
        this.interactions.modify = new ol.interaction.Modify({
            features: this.featureCollection,
            deleteCondition: function (event) {
				logger.debug(`>>> Entering deleteCondition(event=${event})`);
				logger.debug(`createInteractions(): this.typeChoices → ${this.typeChoices}`);
				logger.debug('<<< Exiting createInteractions()');
				logger.debug(`<<< Exiting deleteCondition(event=${event})`);
                return (
                    ol.events.condition.shiftKeyOnly(event) &&
                    ol.events.condition.singleClick(event)
                );
            },
        });

        // Initialize the draw interaction
        let geomType = this.options.geom_name;
        if (geomType === "Geometry" || geomType === "GeometryCollection") {
            // Default to Point, but create icons to switch type
            geomType = "Point";
            this.currentGeometryType = new GeometryTypeControl({
                widget: this,
                type: "Point",
                active: true,
            });
            this.map.addControl(this.currentGeometryType);
            this.map.addControl(
                new GeometryTypeControl({
                    widget: this,
                    type: "LineString",
                    active: false,
                }),
            );
            this.map.addControl(
                new GeometryTypeControl({
                    widget: this,
                    type: "Polygon",
                    active: false,
                }),
            );
            this.typeChoices = true;
        }
        this.interactions.draw = new ol.interaction.Draw({
            features: this.featureCollection,
            type: geomType,
        });

        this.map.addInteraction(this.interactions.draw);
        this.map.addInteraction(this.interactions.modify);
    }

    defaultCenter() {
		logger.debug('>>> Entering defaultCenter()');
        const center = [this.options.default_lon, this.options.default_lat];
        if (this.options.map_srid) {
		logger.debug('<<< Exiting defaultCenter()');
            return ol.proj.transform(
                center,
                "EPSG:4326",
                this.map.getView().getProjection(),
            );
        }
        return center;
    }

    enableDrawing() {
		logger.debug('>>> Entering enableDrawing()');
        this.interactions.draw.setActive(true);
        if (this.typeChoices) {
            // Show geometry type icons
            const divs = document.getElementsByClassName("switch-type");
			logger.debug(`enableDrawing(): divs → ${divs}`);
            for (let i = 0; i !== divs.length; i++) {
                divs[i].style.visibility = "visible";
				logger.debug('<<< Exiting enableDrawing()');
            }
        }
    }

    disableDrawing() {
		logger.debug('>>> Entering disableDrawing()');
        if (this.interactions.draw) {
            this.interactions.draw.setActive(false);
            if (this.typeChoices) {
                // Hide geometry type icons
                const divs = document.getElementsByClassName("switch-type");
				logger.debug(`disableDrawing(): divs → ${divs}`);
                for (let i = 0; i !== divs.length; i++) {
                    divs[i].style.visibility = "hidden";
					logger.debug('<<< Exiting disableDrawing()');
                }
            }
        }
    }

    clearFeatures() {
		logger.debug('>>> Entering clearFeatures()');
        this.featureCollection.clear();
        // Empty textarea widget
        document.getElementById(this.options.id).value = "";
        this.enableDrawing();
		logger.debug('<<< Exiting clearFeatures()');
    }

    serializeFeatures() {
		logger.debug('>>> Entering serializeFeatures()');
        // Three use cases: GeometryCollection, multigeometries, and single geometry
        let geometry = null;
		logger.debug(`serializeFeatures(): geometry → ${geometry}`);
        const features = this.featureOverlay.getSource().getFeatures();
		logger.debug(`serializeFeatures(): features → ${features}`);
        if (this.options.is_collection) {
            if (this.options.geom_name === "GeometryCollection") {
                const geometries = [];
                for (let i = 0; i < features.length; i++) {
                    geometries.push(features[i].getGeometry());
                }
                geometry = new ol.geom.GeometryCollection(geometries);
            } else {
                geometry = features[0].getGeometry().clone();
                for (let j = 1; j < features.length; j++) {
                    switch (geometry.getType()) {
                        case "MultiPoint":
                            geometry.appendPoint(
                                features[j].getGeometry().getPoint(0),
                            );
                            break;
                        case "MultiLineString":
                            geometry.appendLineString(
                                features[j].getGeometry().getLineString(0),
                            );
                            break;
                        case "MultiPolygon":
                            geometry.appendPolygon(
                                features[j].getGeometry().getPolygon(0),
                            );
                    }
                }
            }
        } else {
            if (features[0]) {
                geometry = features[0].getGeometry();
            }
        }
        const jsonFormat = new ol.format.GeoJSON();
		logger.debug(`serializeFeatures(): jsonFormat → ${jsonFormat}`);
        document.getElementById(this.options.id).value =
            jsonFormat.writeGeometry(geometry);
			logger.debug('<<< Exiting serializeFeatures()');
    }
}

// Static property assignment (ES6-compatible)
MapWidget.layerBuilder = {
    nasaWorldview: () => {
        return new ol.layer.Tile({
            source: new ol.source.XYZ({
                attributions: "NASA Worldview",
                maxZoom: 8,
                url:
                    "https://map1{a-c}.vis.earthdata.nasa.gov/wmts-webmerc/" +
                    "BlueMarble_ShadedRelief_Bathymetry/default/%7BTime%7D/" +
                    "GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpg",
            }),
        });
    },
    osm: () => {
        return new ol.layer.Tile({ source: new ol.source.OSM() });
    },
};

function initMapWidgetInSection(section) {
	logger.debug(`>>> Entering initMapWidgetInSection(section=${section})`);
    const maps = [];

    section.querySelectorAll(".dj_map_wrapper").forEach((wrapper) => {
        // Avoid initializing map widget on an empty form.
        if (wrapper.id.includes("__prefix__")) {
            return;
        }
        const textarea_id = wrapper.querySelector("textarea").id;
        const options_script = wrapper.querySelector(
            `script#${textarea_id}_mapwidget_options`,
        );
        const options = JSON.parse(options_script.textContent);
        options.id = textarea_id;
		logger.debug(`initMapWidgetInSection(section=${section}): options.id → ${options.id}`);
        options.map_id = wrapper.querySelector(".dj_map").id;
        maps.push(new MapWidget(options));
    });

	logger.debug(`<<< Exiting initMapWidgetInSection(section=${section})`);
    return maps;
}

document.addEventListener("DOMContentLoaded", () => {
    initMapWidgetInSection(document);
    document.addEventListener("formset:added", (ev) => {
        initMapWidgetInSection(ev.target);
    });
});
