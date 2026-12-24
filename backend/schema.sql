CREATE TABLE accounts (
    id INTEGER NOT NULL,
    name VARCHAR NOT NULL,
    password VARCHAR,
    PRIMARY KEY (id),
    UNIQUE (name)
);

CREATE TABLE jobs (
    id INTEGER NOT NULL,
    owner INTEGER,
    title VARCHAR,
    requirements JSON,
    PRIMARY KEY (id),
    FOREIGN KEY(owner) REFERENCES accounts (id)
);

CREATE INDEX ix_jobs_owner ON jobs (owner);

CREATE TABLE profiles (
    id INTEGER NOT NULL,
    job INTEGER,
    name VARCHAR,
    role VARCHAR,
    years VARCHAR,
    stage VARCHAR,
    body VARCHAR,
    result JSON,
    history JSON,
    created INTEGER,
    PRIMARY KEY (id),
    FOREIGN KEY(job) REFERENCES jobs (id)
);

CREATE INDEX ix_profiles_job ON profiles (job);
