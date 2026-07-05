# MarketLens engine — one target per pipeline stage.
# Sets JAVA_HOME + forces Spark workers onto the venv Python (never system 3.9).

VENV := .venv
PY   := $(VENV)/bin/python
export JAVA_HOME := /opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home
export PYSPARK_PYTHON := $(PWD)/$(VENV)/bin/python
export PYSPARK_DRIVER_PYTHON := $(PWD)/$(VENV)/bin/python

.PHONY: setup etl features train forecast anomaly export all clean

setup:
	python3.13 -m venv $(VENV) || /opt/homebrew/opt/python@3.13/bin/python3.13 -m venv $(VENV)
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -r requirements.txt
	@echo "setup done"

etl:       ## Spark clean + join over the full 607MB -> data/clean/property.parquet
	$(PY) src/etl_spark.py

features:  ## model-ready feature frame (+ cached sample)
	$(PY) src/features.py

train:     ## fair-price regression + metrics + charts
	$(PY) src/train_price.py

forecast:  ## segment median trend + simple forward projection
	$(PY) src/forecast.py

anomaly:   ## mispricing worklist from price-model residuals
	$(PY) src/anomaly.py

export:    ## write JSON artifacts into web/public/data
	$(PY) src/export_web.py

all: etl features train forecast anomaly export

clean:
	rm -rf data/clean data/features.parquet data/features_sample.parquet data/app spark-warehouse metastore_db derby.log
