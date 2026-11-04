
package com.ds.auth.repository;

import com.ds.auth.entity.Credential;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;
import java.util.UUID;

public interface CredentialRepository
        extends JpaRepository<Credential, UUID> {

    Optional<Credential> findByUsername(String username);

    Optional<Credential> findByUserId(UUID userId);

    boolean existsByUsername(String username);

    boolean existsByUserId(UUID userId);
}
