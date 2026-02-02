CREATE TABLE nodes (
    id BIGINT PRIMARY KEY,
    lat DOUBLE PRECISION,
    lon DOUBLE PRECISION
);

CREATE TABLE edges (
    source BIGINT,
    target BIGINT,
    length DOUBLE PRECISION,
    PRIMARY KEY (source, target)
);

CREATE TABLE vehicles (
    id SERIAL PRIMARY KEY,
    type TEXT,
    capacity INTEGER,
    start_node BIGINT
);

CREATE TABLE packages (
    id SERIAL PRIMARY KEY,
    pickup_node BIGINT,
    dropoff_node BIGINT,
    weight INTEGER
);
