CREATE DATABASE trading;
CREATE schema raw;
CREATE schema staging;
create schema dbo;
create schema lab;

CREATE TABLE dbo."attribute" (
	attribute_id int4 NOT NULL,
	attribute_nm varchar(30) NOT NULL,
	attribute_descr varchar(250) NULL,
	last_update_tm timestamp DEFAULT now() NULL,
	CONSTRAINT attribute_pkey PRIMARY KEY (attribute_nm)
);
CREATE TABLE dbo.attribute_xref (
	attribute_id int4 NOT NULL,
	source_attribute_id varchar(50) NULL,
	data_source_id int4 NOT NULL,
	last_update_dt timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT attribute_xref_pkey PRIMARY KEY (attribute_id, data_source_id)
);
CREATE TABLE dbo.components (
	index_name varchar(20) NOT NULL,
	ticker varchar(10) NOT NULL,
	company varchar(50) NULL,
	sector varchar(100) NULL,
	subindustry varchar(100) NULL,
	pub_from_dt timestamp NOT NULL,
	pub_to_dt timestamp DEFAULT '2099-12-31 00:00:00'::timestamp without time zone NULL,
	last_update_dt timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT components_pkey PRIMARY KEY (index_name, ticker, pub_from_dt)
);
CREATE TABLE dbo.data_source (
	data_source_id int4 NOT NULL,
	data_source varchar(250) NULL,
	last_update_dt timestamp(0) DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT data_source_pkey PRIMARY KEY (data_source_id)
);
CREATE TABLE dbo.entity (
	entity_id serial4 NOT NULL,
	ticker varchar(20) NOT NULL,
	"class" varchar(50) NOT NULL,
	subclass varchar(50) NULL,
	descr varchar(250) NULL,
	enabled varchar(2) DEFAULT 'Y'::character varying NULL,
	bench int4 DEFAULT 0 NULL,
	last_update_tm timestamp DEFAULT now() NULL,
	underlying varchar(20) NULL,
	multple float8 NULL,
	CONSTRAINT entity_pkey PRIMARY KEY (ticker, class)
);
CREATE TABLE dbo.intraday (
	asof timestamp(0) NULL,
	ticker varchar(50) NULL,
	attribute_id int4 NULL,
	px_last float8 NULL,
	last_update_dt timestamp(0) DEFAULT CURRENT_TIMESTAMP NULL
);
CREATE TABLE dbo.mark (
	bdate date NULL,
	ticker varchar(50) NULL,
	price float8 NULL
);
CREATE TABLE dbo.time_series_float (
	ts_dt timestamp(0) NOT NULL,
	entity_id int4 NOT NULL,
	attribute_id int4 NOT NULL,
	data_source_id int4 NOT NULL,
	ts_value_float float8 NULL,
	pub_from_dt timestamp(0) NOT NULL,
	pub_to_dt timestamp(0) NULL,
	last_update timestamp(0) DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT time_series_float_pkey PRIMARY KEY (ts_dt, entity_id, attribute_id, data_source_id, pub_from_dt)
);
CREATE TABLE raw.components (
	index_name varchar(20) NULL,
	ticker varchar(10) NULL,
	company varchar(50) NULL,
	sector varchar(100) NULL,
	subindustry varchar(100) NULL
);
CREATE TABLE raw.equity_financial (
	"date" timestamp(0) NULL,
	ticker varchar(100) NULL,
	currentprice float8 NULL,
	marketcap float8 NULL,
	fiftytwoweeklow float8 NULL,
	fiftytwoweekhigh float8 NULL,
	dividendyield float8 NULL,
	sharesoutstanding float8 NULL,
	floatshares float8 NULL,
	shortratio float8 NULL,
	profitmargins float8 NULL,
	bookvalue float8 NULL,
	totalcash float8 NULL,
	totaldebt float8 NULL,
	totalrevenue float8 NULL,
	ebitda float8 NULL,
	freecashflow float8 NULL,
	operatingcashflow float8 NULL,
	operatingmargins float8 NULL,
	earningsgrowth float8 NULL,
	pricetosalestrailing12months float8 NULL,
	pricetobook float8 NULL,
	trailingpe float8 NULL
);
CREATE TABLE raw.yahoo_equity_data (
	ticker varchar(100) NULL,
	"date" timestamp(0) NULL,
	"open" float8 NULL,
	high float8 NULL,
	low float8 NULL,
	"close" float8 NULL,
	volume float8 NULL,
	dividend float8 NULL,
	split float8 NULL
);

CREATE TABLE raw.yahoo_index_data (
	ticker varchar(100) NULL,
	"date" timestamp(0) NULL,
	"open" float8 NULL,
	high float8 NULL,
	low float8 NULL,
	"close" float8 NULL,
	volume float8 NULL
);

CREATE TABLE raw.yahoo_rate_data (
	ticker varchar(100) NULL,
	"date" timestamp(0) NULL,
	"open" float8 NULL,
	high float8 NULL,
	low float8 NULL,
	"close" float8 NULL
);
CREATE TABLE staging.staging_time_series (
	run_id int4 NULL,
	ts_dt timestamp(0) NULL,
	entity_id int4 NOT NULL,
	attribute_id int4 NOT NULL,
	data_source_id int4 NOT NULL,
	ts_value_float float8 NULL,
	pub_dt timestamp(0) NULL,
	CONSTRAINT staging_time_series_pkey PRIMARY KEY (entity_id, attribute_id, data_source_id)
);


CREATE TABLE lab.model_number_predict (
	run_date timestamp(0) NULL,
	ticker varchar(30) NULL,
	dtts timestamp(0) NULL,
	fc_dt timestamp(0) NULL,
	"close" float8 NULL,
	fc_ret float8 NULL,
	fc_type varchar(30) NULL,
	predict float8 NULL,
	nday float8 NULL,
	accuracy float8 NULL,
	rmse float8 NULL,
	mae float8 NULL,
	r2 float8 NULL,
	vol float8 NULL,
	rand_state float8 NULL,
	model_ver float8 NULL,
	last_update_dt timestamp(0) NULL
);
CREATE TABLE dbo.ohlcv (
	dtts timestamp NOT NULL,
	entity_id int4 NOT NULL,
	"open" float8 NULL,
	high float8 NULL,
	low float8 NULL,
	"close" float8 NULL,
	volume float8 NULL,
	data_source_id int4 NOT NULL,
	last_update_dt timestamp NULL,
	CONSTRAINT ohlcv_pkey PRIMARY KEY (entity_id, dtts, data_source_id)
);

CREATE TABLE raw.ohlc (
	ticker varchar(20) NULL,
	"date" timestamp(0) NULL,
	"open" float8 NULL,
	high float8 NULL,
	low float8 NULL,
	"close" float8 NULL,
	data_source_id int4 NULL
);