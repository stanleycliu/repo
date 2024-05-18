CREATE SCHEMA dbo;
CREATE SCHEMA staging;
CREATE SCHEMA raw;
CREATE SEQUENCE run_id START 1;
CREATE SEQUENCE request_id START 1;

#select nextval('run_id')

CREATE TABLE (bdate date, ticker varchar(50),field varchar(50), 
			  ts_value float)

SELECT * FROM dbo.mark
--"postgres"
select current_user, now()

--INSERT INTO dbo.mark (bdate,ticker,price)
--VALUES ('20240420','TEST',100),
--       ('20240419','TEST',99)

CREATE TABLE dbo.attribute(attribute_id SERIAL PRIMARY KEY,
attribute_nm varchar(30),
attribute_descr varchar(250))
;

update dbo.attribute
set attribute_nm='Close'
where attribute_id=1

select * from dbo.attribute

insert into dbo.attribute (attribute_id,attribute_nm,attribute_descr)
VALUES (1,'Close_Price','End of day close price of a security'),
(2,'Volume','End of day volume of a security')

insert into dbo.attribute (attribute_id,attribute_nm,attribute_descr)
VALUES (3,'Dividends','Dividend amount of a security' ),
(4,'Split','Split ratio of a security' )
	  ;
insert into 
(attribute_nm,attribute_descr)
VALUES('New','Test')



insert into dbo.attribute (attribute_id,attribute_nm,attribute_descr)
VALUES (5,'Open','Open price of a security'),
 (6,'High','High price of a security'),
 (7,'Low','Low price of a security')

drop table dbo.entity

CREATE TABLE dbo.entity(entity_id SERIAL PRIMARY KEY,
ticker varchar(20),
class varchar(50),	
subclass varchar(50),	
descr varchar(250),
enabled varchar(2) default 'Y')
;
/*
alter table dbo.entity
add column enabled varchar(2)
alter table dbo.entity
alter column enabled set default  'Y'
update dbo.entity
set enabled='Y'
*/


drop table dbo.test_date
	
CREATE TABLE dbo.test_date( ts TIMESTAMP(0), 
    tstz TIMESTAMPTZ(0) )
insert into dbo.test_date
select CURRENT_TIMESTAMP,CURRENT_TIMESTAMP

select cast(t.ts as date) dt, t.* from  dbo.test_date t

CREATE TABLE dbo.time_series_float(
ts_dt TIMESTAMP(0),
entity_id int,
attribute_id int,
data_source_id int,
ts_value_float float,
pub_from_dt TIMESTAMP(0),
pub_to_dt 	TIMESTAMP(0),
last_update TIMESTAMP(0),	
PRIMARY KEY (entity_id, attribute_id, data_source_id)	
)

CREATE TABLE dbo.data_source(
	data_source_id int primary key, 
	data_source varchar(250), 
	last_update_dt TIMESTAMP(0) default CURRENT_TIMESTAMP)

CREATE TABLE dbo.intraday(asof TIMESTAMP(0), 
						  ticker varchar(50),
						  attribute_id int, 
			  			 px_last float,
						 last_update_dt TIMESTAMP(0) default CURRENT_TIMESTAMP)
			  
			  
select * from dbo.data_source

