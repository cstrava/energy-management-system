package com.ds.device.sync;

import com.rabbitmq.client.AMQP;
import com.rabbitmq.client.Channel;
import com.rabbitmq.client.Connection;
import com.rabbitmq.client.ConnectionFactory;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.scheduling.annotation.Scheduled;

import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicBoolean;

@Configuration
@EnableScheduling
public class Synchronization implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(Synchronization.class);
    private final JdbcTemplate database;
    private final ConnectionFactory rabbit = new ConnectionFactory();
    private volatile boolean initialized;
    private Connection connection;

    public Synchronization(JdbcTemplate database, @Value("${RABBITMQ_URL:amqp://ems:ems@localhost:5672/%2F}") String url)
            throws Exception {
        this.database = database;
        rabbit.setUri(url);
        rabbit.setAutomaticRecoveryEnabled(false);
        rabbit.setConnectionTimeout(3000);
    }

    @Override
    public void run(ApplicationArguments arguments) throws Exception {
        database.execute(new ClassPathResource("synchronization.sql").getContentAsString(StandardCharsets.UTF_8));
        initialized = true;
    }

    @Scheduled(fixedDelay = 1000)
    public void dispatch() {
        if (!initialized) {
            return;
        }
        try {
            if (connection == null || !connection.isOpen()) {
                connection = rabbit.newConnection();
            }
            try (Channel channel = connection.createChannel()) {
                synchronize(channel);
            }
        } catch (Exception error) {
            log.warn("Synchronization will retry: {}", error.getMessage());
        }
    }

    private void synchronize(Channel channel) throws Exception {
        channel.exchangeDeclare("synchronization", "topic", true);
        channel.queueDeclare("sync.monitoring", true, false, false, null);
        channel.queueBind("sync.monitoring", "synchronization", "device");
            synchronizeUsers(channel);
        channel.confirmSelect();
        var returned = new AtomicBoolean();
        channel.addReturnListener(message -> returned.set(true));
        var pending = database.query("""
                SELECT revision, payload || jsonb_build_object('revision', revision) AS event
                FROM sync_outbox ORDER BY revision LIMIT 100
                """, (row, index) -> new Event(row.getLong("revision"), row.getString("event")));
        for (Event event : pending) {
            returned.set(false);
            channel.basicPublish("synchronization", "device", true,
                    new AMQP.BasicProperties.Builder().contentType("application/json").deliveryMode(2).build(),
                    event.payload().getBytes(StandardCharsets.UTF_8));
            channel.waitForConfirmsOrDie(5000);
            if (returned.get()) {
                throw new IllegalStateException("Synchronization message was unroutable");
            }
            database.update("DELETE FROM sync_outbox WHERE revision = ?", event.revision());
        }
    }

    private void synchronizeUsers(Channel channel) throws Exception {
        channel.queueDeclare("sync.devices", true, false, false, null);
        channel.queueBind("sync.devices", "synchronization", "user");
        for (int count = 0; count < 100; count++) {
            var delivery = channel.basicGet("sync.devices", false);
            if (delivery == null) {
                return;
            }
            String payload = new String(delivery.getBody(), StandardCharsets.UTF_8);
            database.update("""
                    WITH changed AS (
                        INSERT INTO known_users (id, revision, deleted)
                        SELECT (data->>'id')::uuid, (data->>'revision')::bigint, (data->>'deleted')::boolean
                        FROM (SELECT ?::jsonb AS data) event
                        ON CONFLICT (id) DO UPDATE SET revision = excluded.revision, deleted = excluded.deleted
                        WHERE known_users.revision < excluded.revision
                        RETURNING id, deleted
                    )
                    UPDATE devices SET user_id = NULL
                    FROM changed WHERE changed.deleted AND devices.user_id = changed.id
                    """, payload);
            channel.basicAck(delivery.getEnvelope().getDeliveryTag(), false);
        }
    }

    private record Event(long revision, String payload) {}
}
