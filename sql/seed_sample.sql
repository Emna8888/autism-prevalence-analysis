-- Small sample so the dashboard/OLAP can be built before the ETL is finished.
INSERT INTO dim_date VALUES (1966,1966,1960),(1970,1970,1970),(1964,1964,1960),(1967,1967,1960),(2004,2004,2000),(2000,2000,2000);

INSERT INTO dim_geography (country, area, region, continent) VALUES
 ('England','County of Middlesex','Northern Europe','Europe'),
 ('USA','Wisconsin','Northern America','North America'),
 ('Japan','Fukushima','Eastern Asia','Asia');

INSERT INTO dim_method (case_identification_method, method_group) VALUES
 ('survey (multi-stage)','Survey'),('health records','Health records');
INSERT INTO dim_criterion (case_criterion, criterion_group) VALUES
 ('Kanner','Kanner/Rutter'),('DSM-IV','DSM');
INSERT INTO dim_age_group (age_min, age_max, age_band) VALUES (8,10,'6-11'),(2,12,'0-12');

INSERT INTO dim_study (author, title, publication_link, autism_types_included) VALUES
 ('Lotter','Epidemiology of autistic conditions in young children','https://example.org/1','autistic condition'),
 ('Treffert','Epidemiology of infantile autism','https://example.org/2','classic infantile autism'),
 ('Geier','A comparison of autism prevalence','https://example.org/3','autism');

INSERT INTO fact_prevalence
 (study_key,geography_key,method_key,criterion_key,age_group_key,publication_year_key,study_start_year_key,study_end_year_key,
  sample_size,number_of_cases,asd_prevalence_per_1000,ci_lower,ci_upper,male_female_ratio,iq_below_70_pct,non_verbal_pct)
VALUES
 (1,1,1,1,1,1966,1964,1964,78000,35,0.45,0.32,0.62,2.6,84,59),
 (2,2,2,1,2,1970,1967,1967,899750,69,0.077,0.06,0.10,3.1,NULL,NULL),
 (3,3,2,2,2,2004,2000,2000,3891494,10813,2.78,2.72,2.83,NULL,NULL,NULL);
