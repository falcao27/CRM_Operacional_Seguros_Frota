-- Prime Valle · Ramos Frota — schema MySQL 8 (gerado a partir de app/models.py)
CREATE DATABASE IF NOT EXISTS prime_valle_frota CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE prime_valle_frota;

CREATE TABLE clientes (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nome VARCHAR(200) NOT NULL, 
	fantasia VARCHAR(200), 
	cpf_cnpj VARCHAR(20), 
	ie VARCHAR(30), 
	cnae VARCHAR(20), 
	descricao_cnae VARCHAR(300), 
	logradouro VARCHAR(200), 
	numero VARCHAR(20), 
	complemento VARCHAR(100), 
	bairro VARCHAR(100), 
	cidade VARCHAR(100), 
	uf VARCHAR(2), 
	cep VARCHAR(10), 
	email VARCHAR(160), 
	setores VARCHAR(200), 
	observacoes TEXT, 
	ativo BOOL NOT NULL, 
	criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE UNIQUE INDEX ix_clientes_cpf_cnpj ON clientes (cpf_cnpj);
CREATE INDEX ix_clientes_nome ON clientes (nome);

CREATE TABLE corretoras (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nome VARCHAR(160) NOT NULL, 
	ativo BOOL NOT NULL, 
	criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE UNIQUE INDEX ix_corretoras_nome ON corretoras (nome);

CREATE TABLE seguradoras (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	nome VARCHAR(120) NOT NULL, 
	ativo BOOL NOT NULL, 
	criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE UNIQUE INDEX ix_seguradoras_nome ON seguradoras (nome);

CREATE TABLE apolices (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	cliente_id INTEGER NOT NULL, 
	seguradora_id INTEGER NOT NULL, 
	ramo VARCHAR(60) NOT NULL, 
	numero VARCHAR(60) NOT NULL, 
	inicio_vigencia DATE, 
	fim_vigencia DATE, 
	qtde_itens INTEGER NOT NULL, 
	premio_total NUMERIC(14, 2) NOT NULL, 
	premio_liquido NUMERIC(14, 2) NOT NULL, 
	observacoes TEXT, 
	cancelada BOOL NOT NULL, 
	data_60 DATE, 
	status_60 VARCHAR(60), 
	data_30 DATE, 
	status_30 VARCHAR(60), 
	status_renovacao VARCHAR(60), 
	criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_apolice_seguradora_numero UNIQUE (seguradora_id, numero), 
	FOREIGN KEY(cliente_id) REFERENCES clientes (id) ON DELETE CASCADE, 
	FOREIGN KEY(seguradora_id) REFERENCES seguradoras (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_apolices_seguradora_id ON apolices (seguradora_id);
CREATE INDEX ix_apolices_ramo ON apolices (ramo);
CREATE INDEX ix_apolices_fim_vigencia ON apolices (fim_vigencia);
CREATE INDEX ix_apolices_cliente_id ON apolices (cliente_id);

CREATE TABLE contatos (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	cliente_id INTEGER NOT NULL, 
	nome VARCHAR(160) NOT NULL, 
	cargo VARCHAR(100), 
	tipo VARCHAR(40) NOT NULL, 
	email VARCHAR(160), 
	principal BOOL NOT NULL, 
	observacoes TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(cliente_id) REFERENCES clientes (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_contatos_cliente_id ON contatos (cliente_id);

CREATE TABLE apolice_corretoras (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	apolice_id INTEGER NOT NULL, 
	corretora_id INTEGER NOT NULL, 
	comissao_percentual NUMERIC(6, 2) NOT NULL, 
	comissao_valor NUMERIC(14, 2) NOT NULL, 
	principal BOOL NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(apolice_id) REFERENCES apolices (id) ON DELETE CASCADE, 
	FOREIGN KEY(corretora_id) REFERENCES corretoras (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_apolice_corretoras_corretora_id ON apolice_corretoras (corretora_id);
CREATE INDEX ix_apolice_corretoras_apolice_id ON apolice_corretoras (apolice_id);

CREATE TABLE cotacoes (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	apolice_id INTEGER NOT NULL, 
	seguradora_id INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	valor NUMERIC(14, 2), 
	motivo_recusa VARCHAR(255), 
	data DATE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(apolice_id) REFERENCES apolices (id) ON DELETE CASCADE, 
	FOREIGN KEY(seguradora_id) REFERENCES seguradoras (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_cotacoes_seguradora_id ON cotacoes (seguradora_id);
CREATE INDEX ix_cotacoes_apolice_id ON cotacoes (apolice_id);

CREATE TABLE endossos (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	apolice_id INTEGER NOT NULL, 
	numero VARCHAR(60), 
	data DATE NOT NULL, 
	itens_incluidos INTEGER NOT NULL, 
	itens_excluidos INTEGER NOT NULL, 
	premio NUMERIC(14, 2) NOT NULL, 
	descricao TEXT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(apolice_id) REFERENCES apolices (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_endossos_apolice_id ON endossos (apolice_id);

CREATE TABLE movimentacoes (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	apolice_id INTEGER NOT NULL, 
	data_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
	tipo VARCHAR(40) NOT NULL, 
	descricao TEXT, 
	usuario VARCHAR(100), 
	PRIMARY KEY (id), 
	FOREIGN KEY(apolice_id) REFERENCES apolices (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_movimentacoes_data_hora ON movimentacoes (data_hora);
CREATE INDEX ix_movimentacoes_apolice_id ON movimentacoes (apolice_id);

CREATE TABLE parcelas (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	apolice_id INTEGER NOT NULL, 
	numero INTEGER NOT NULL, 
	vencimento DATE NOT NULL, 
	valor NUMERIC(14, 2) NOT NULL, 
	data_pagamento DATE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(apolice_id) REFERENCES apolices (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_parcelas_vencimento ON parcelas (vencimento);
CREATE INDEX ix_parcelas_apolice_id ON parcelas (apolice_id);

CREATE TABLE telefones (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	contato_id INTEGER NOT NULL, 
	numero VARCHAR(30) NOT NULL, 
	tipo VARCHAR(20) NOT NULL, 
	principal BOOL NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(contato_id) REFERENCES contatos (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX ix_telefones_contato_id ON telefones (contato_id);
