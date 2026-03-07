CREATE SCHEMA "public";
CREATE TABLE "connections" (
	"id" serial PRIMARY KEY,
	"street_id_from" integer NOT NULL UNIQUE,
	"street_id_to" integer NOT NULL UNIQUE,
	"distance" numeric(10, 6),
	"latitude" numeric(10, 8),
	"longitude" numeric(11, 8),
	"intersection_name" varchar(255),
	"created_at" timestamp DEFAULT CURRENT_TIMESTAMP,
	CONSTRAINT "connections_street_id_from_street_id_to_key" UNIQUE("street_id_from","street_id_to")
);
CREATE TABLE "consolidated_connections" (
	"id" serial PRIMARY KEY,
	"street_name_id_from" integer NOT NULL UNIQUE,
	"street_name_id_to" integer NOT NULL UNIQUE,
	"connection_count" integer DEFAULT 1,
	"avg_distance" numeric(10, 6),
	"created_at" timestamp DEFAULT CURRENT_TIMESTAMP,
	CONSTRAINT "consolidated_connections_street_name_id_from_street_name_id_key" UNIQUE("street_name_id_from","street_name_id_to")
);
CREATE TABLE "street_names" (
	"id" serial PRIMARY KEY,
	"name" varchar(255) NOT NULL CONSTRAINT "street_names_name_key" UNIQUE,
	"total_length_km" numeric(12, 3),
	"segment_count" integer,
	"primary_highway_type" varchar(50),
	"avg_lanes" numeric(5, 2),
	"has_maxspeed" boolean,
	"is_oneway" boolean,
	"ref" varchar(100),
	"center_lat" numeric(10, 8),
	"center_lon" numeric(11, 8),
	"created_at" timestamp DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE "street_segments" (
	"id" serial PRIMARY KEY,
	"street_name_id" integer NOT NULL UNIQUE,
	"street_segment_id" integer NOT NULL UNIQUE,
	"segment_order" integer,
	"created_at" timestamp DEFAULT CURRENT_TIMESTAMP,
	CONSTRAINT "street_segments_street_name_id_street_segment_id_key" UNIQUE("street_name_id","street_segment_id")
);
CREATE TABLE "streets" (
	"id" serial PRIMARY KEY,
	"osm_way_id" varchar(50) CONSTRAINT "streets_osm_way_id_key" UNIQUE,
	"name" varchar(255) NOT NULL,
	"latitude" numeric(10, 8),
	"longitude" numeric(11, 8),
	"highway_type" varchar(50),
	"surface" varchar(50),
	"lanes" integer,
	"maxspeed" varchar(20),
	"oneway" boolean,
	"ref" varchar(100),
	"length_km" numeric(10, 3),
	"created_at" timestamp DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX "connections_pkey" ON "connections" ("id");
CREATE UNIQUE INDEX "connections_street_id_from_street_id_to_key" ON "connections" ("street_id_from","street_id_to");
CREATE INDEX "idx_connections_from" ON "connections" ("street_id_from");
CREATE INDEX "idx_connections_to" ON "connections" ("street_id_to");
CREATE UNIQUE INDEX "consolidated_connections_pkey" ON "consolidated_connections" ("id");
CREATE UNIQUE INDEX "consolidated_connections_street_name_id_from_street_name_id_key" ON "consolidated_connections" ("street_name_id_from","street_name_id_to");
CREATE INDEX "idx_consolidated_from" ON "consolidated_connections" ("street_name_id_from");
CREATE INDEX "idx_street_names_name" ON "street_names" ("name");
CREATE UNIQUE INDEX "street_names_name_key" ON "street_names" ("name");
CREATE UNIQUE INDEX "street_names_pkey" ON "street_names" ("id");
CREATE INDEX "idx_street_segment_name_id" ON "street_segments" ("street_name_id");
CREATE UNIQUE INDEX "street_segments_pkey" ON "street_segments" ("id");
CREATE UNIQUE INDEX "street_segments_street_name_id_street_segment_id_key" ON "street_segments" ("street_name_id","street_segment_id");
CREATE INDEX "idx_street_name" ON "streets" ("name");
CREATE UNIQUE INDEX "streets_osm_way_id_key" ON "streets" ("osm_way_id");
CREATE UNIQUE INDEX "streets_pkey" ON "streets" ("id");
ALTER TABLE "connections" ADD CONSTRAINT "connections_street_id_from_fkey" FOREIGN KEY ("street_id_from") REFERENCES "streets"("id") ON DELETE CASCADE;
ALTER TABLE "connections" ADD CONSTRAINT "connections_street_id_to_fkey" FOREIGN KEY ("street_id_to") REFERENCES "streets"("id") ON DELETE CASCADE;
ALTER TABLE "consolidated_connections" ADD CONSTRAINT "consolidated_connections_street_name_id_from_fkey" FOREIGN KEY ("street_name_id_from") REFERENCES "street_names"("id") ON DELETE CASCADE;
ALTER TABLE "consolidated_connections" ADD CONSTRAINT "consolidated_connections_street_name_id_to_fkey" FOREIGN KEY ("street_name_id_to") REFERENCES "street_names"("id") ON DELETE CASCADE;
ALTER TABLE "street_segments" ADD CONSTRAINT "street_segments_street_name_id_fkey" FOREIGN KEY ("street_name_id") REFERENCES "street_names"("id") ON DELETE CASCADE;
ALTER TABLE "street_segments" ADD CONSTRAINT "street_segments_street_segment_id_fkey" FOREIGN KEY ("street_segment_id") REFERENCES "streets"("id") ON DELETE CASCADE;