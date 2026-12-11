CREATE TABLE public.application_train_qc (
    sk_id_curr integer PRIMARY KEY,
    target smallint NOT NULL CHECK (target IN (0, 1)),
    amt_income_total numeric,
    amt_credit numeric,
    amt_annuity numeric
);

CREATE TABLE public.previous_application_qc (
    sk_id_curr integer NOT NULL,
    sk_id_prev integer PRIMARY KEY,
    name_contract_status text NOT NULL
);

CREATE TABLE public.bureau_qc (
    sk_id_curr integer NOT NULL,
    sk_id_bureau integer PRIMARY KEY
);
