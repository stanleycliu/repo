CREATE SCHEMA dbo;

CREATE TABLE (bdate date, ticker varchar(50),field varchar(50), 
			  ts_value float)

			  

--"postgres"
select current_user, now()

--INSERT INTO dbo.mark (bdate,ticker,price)
--VALUES ('20240420','TEST',100),
--       ('20240419','TEST',99)

CREATE TABLE dbo.attribute(attribute_id SERIAL PRIMARY KEY,
attribute_nm varchar(30),
attribute_descr varchar(250))
;


select * from dbo.attribute

insert into dbo.attribute (attribute_id,attribute_nm,attribute_descr)
VALUES (1,'Close_Price','End of day close price of a security'),
(2,'Volume','End of day volume of a security')

insert into dbo.attribute (attribute_id,attribute_nm,attribute_descr)
VALUES (3,'Dividends','Dividend amount of a security' ),
(4,'Split','Split ratio of a security' )
	   ;

	   
CREATE TABLE dbo.entity(entity_id SERIAL PRIMARY KEY,
ticker varchar(20),
entity_class varchar(20),
entity_subclass varchar(50),						
entity_descr varchar(250))
;
SELECT CURRENT_TIMESTAMP;

CREATE SEQUENCE tablename_colname_seq AS integer;
CREATE TABLE tablename (
    colname integer NOT NULL DEFAULT nextval('tablename_colname_seq')
);
ALTER SEQUENCE tablename_colname_seq OWNED BY tablename.colname;

create table dbo.time_series_float (ts_dt timestamp , 
entity_id int, 
attribute_id int, 
ts_float float,
last_update timestamp default CURRENT_TIMESTAMP,
primary key (ts_dt, entity_id,attribute_id)
)

select * from dbo.entity
;




