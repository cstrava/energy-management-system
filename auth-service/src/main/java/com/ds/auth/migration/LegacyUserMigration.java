
package com.ds.auth.migration;

import com.ds.auth.entity.Credential;
import com.ds.auth.repository.CredentialRepository;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.UUID;

@Component
@ConditionalOnProperty(
        name = "app.migration.legacy-users",
        havingValue = "true"
)
public class LegacyUserMigration implements ApplicationRunner {

    private final CredentialRepository repository;
    private final PasswordEncoder passwordEncoder;

    @Value("${legacy.users.jdbc-url}")
    private String jdbcUrl;

    @Value("${legacy.users.username}")
    private String dbUsername;

    @Value("${legacy.users.password}")
    private String dbPassword;

    public LegacyUserMigration(
            CredentialRepository repository,
            PasswordEncoder passwordEncoder) {
        this.repository = repository;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    public void run(ApplicationArguments args) throws Exception {

        int migrated = 0;
        int skipped = 0;

        try (Connection connection = DriverManager.getConnection(
                jdbcUrl, dbUsername, dbPassword);
             PreparedStatement statement = connection.prepareStatement(
                     "SELECT id, username, password, role FROM users");
             ResultSet rs = statement.executeQuery()) {

            while (rs.next()) {
                UUID userId = rs.getObject("id", UUID.class);
                String username = rs.getString("username");
                String password = rs.getString("password");
                String role = rs.getString("role");

                boolean existingUser = repository.existsByUserId(userId);
                boolean existingUsername = repository.existsByUsername(username);

                if (existingUser || existingUsername) {
                    if (existingUser && existingUsername &&
                            repository.findByUsername(username)
                                    .map(c -> c.getUserId().equals(userId))
                                    .orElse(false)) {
                        skipped++;
                        continue;
                    }

                    throw new IllegalStateException(
                            "Conflicting credential for user: " + username
                    );
                }

                if (password == null || password.isBlank()) {
                    throw new IllegalStateException(
                            "Missing password for: " + username
                    );
                }

                if (!"ADMIN".equals(role) && !"CLIENT".equals(role)) {
                    throw new IllegalStateException(
                            "Invalid role for: " + username
                    );
                }

                Credential credential = new Credential(
                        userId,
                        username,
                        passwordEncoder.encode(password),
                        role
                );

                repository.save(credential);
                migrated++;
            }
        }

        System.out.println("Migration completed. Migrated: "
                + migrated + ", skipped: " + skipped);
    }
}
