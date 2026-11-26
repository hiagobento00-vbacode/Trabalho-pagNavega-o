
CREATE DATABASE IF NOT EXISTS brownie_mania
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE brownie_mania;


CREATE TABLE usuarios (
    id_usuario BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome VARCHAR(100) NOT NULL,
    telefone VARCHAR(20),
    data_nascimento DATE,
    logradouro VARCHAR(150),
    bairro VARCHAR(100),
    complemento VARCHAR(100),
    numero VARCHAR(20),
    cep VARCHAR(10),
    cidade VARCHAR(100),
    estado CHAR(2),
    email VARCHAR(150) NOT NULL,
    senha VARCHAR(255) NOT NULL,

    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    deletado_em DATETIME NULL,

    CONSTRAINT pk_usuarios PRIMARY KEY (id_usuario),
    CONSTRAINT uq_usuarios_email UNIQUE (email)
);


CREATE TABLE sugestoes (
    id_sugestao BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    usuario_id BIGINT UNSIGNED NOT NULL,
    sugestao TEXT NOT NULL,

    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    deletado_em DATETIME NULL,

    CONSTRAINT pk_sugestoes PRIMARY KEY (id_sugestao),

    CONSTRAINT fk_sugestoes_usuario
        FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id_usuario)
);


CREATE TABLE encomendas (
    id_encomenda BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    usuario_id BIGINT UNSIGNED NOT NULL,
    produto VARCHAR(150) NOT NULL,
    data_entrega DATE NOT NULL,

    criado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    atualizado_em DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    deletado_em DATETIME NULL,

    CONSTRAINT pk_encomendas PRIMARY KEY (id_encomenda),

    CONSTRAINT fk_encomendas_usuario
        FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id_usuario)
);
