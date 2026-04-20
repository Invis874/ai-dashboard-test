-- Создание таблицы orders для хранения заказов из RetailCRM API v5
CREATE TABLE IF NOT EXISTS orders (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,

    -- Основные поля
    ext_id BIGINT UNIQUE NOT NULL,              -- ID заказа в RetailCRM
    number TEXT,                                -- Номер заказа (например, "102A")
    created_at TIMESTAMP WITH TIME ZONE,        -- Дата создания
    status TEXT,                                -- Статус (строка, не объект!)
    order_type TEXT,                            -- orderType
    order_method TEXT,                          -- orderMethod
    currency TEXT,                              -- Валюта

    -- Суммы
    total_price NUMERIC,                        -- totalSum

    -- Клиент
    customer TEXT,                              -- JSON объект клиента
    first_name TEXT,                             -- Имя из customer
    last_name TEXT,                              -- Фамилия из customer
    phone TEXT,                                 -- Телефон из customer
    email TEXT,                                 -- Email из customer

    -- Доставка и товары
    delivery TEXT,
    items TEXT,
    
    -- Мета
    slug BIGINT,
    raw_data JSONB                          -- Полные данные
);

-- Индексы
CREATE INDEX IF NOT EXISTS idx_orders_ext_id ON orders(ext_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at);
CREATE INDEX IF NOT EXISTS idx_orders_order_type ON orders(order_type);
