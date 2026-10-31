
package com.ds.auth.service;

import com.ds.auth.client.UserServiceClient;
import com.ds.auth.dto.LoginRequestDTO;
import com.ds.auth.dto.LoginResponseDTO;
import com.ds.auth.dto.RegisterRequestDTO;
import com.ds.auth.dto.RegisterResponseDTO;
import com.ds.auth.entity.Credential;
import com.ds.auth.repository.CredentialRepository;
import com.ds.auth.security.JwtService;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.util.UUID;

@Service
public class AuthService {

    private final CredentialRepository credentialRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final UserServiceClient userServiceClient;

    public AuthService(
            CredentialRepository credentialRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService,
            UserServiceClient userServiceClient) {

        this.credentialRepository = credentialRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.userServiceClient = userServiceClient;
    }

    public LoginResponseDTO login(LoginRequestDTO request) {

        Credential credential = credentialRepository
                .findByUsername(request.username())
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.UNAUTHORIZED,
                        "Invalid username or password"
                ));

        if (!passwordEncoder.matches(
                request.password(),
                credential.getPasswordHash())) {

            throw new ResponseStatusException(
                    HttpStatus.UNAUTHORIZED,
                    "Invalid username or password"
            );
        }

        String token = jwtService.generateToken(credential);

        return new LoginResponseDTO(
                token,
                "Bearer",
                credential.getUserId(),
                credential.getUsername(),
                credential.getRole()
        );
    }

    public RegisterResponseDTO register(RegisterRequestDTO request) {

        if (credentialRepository.existsByUsername(request.username())) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT,
                    "Username already exists"
            );
        }

        UUID userId = UUID.randomUUID();

        String passwordHash =
                passwordEncoder.encode(request.password());

        Credential credential = new Credential(
                userId,
                request.username(),
                passwordHash,
                "CLIENT"
        );

        try {
            credentialRepository.saveAndFlush(credential);
        } catch (DataIntegrityViolationException ex) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT,
                    "Username already exists",
                    ex
            );
        }

        try {
            userServiceClient.createClientProfile(
                    userId,
                    request.username(),
                    request.name()
            );
        } catch (RestClientException ex) {

            // Compensam eroarea daca User Service a esuat.
            credentialRepository.deleteById(credential.getId());

            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY,
                    "Could not create user profile",
                    ex
            );
        }

        return new RegisterResponseDTO(
                userId,
                request.username(),
                request.name(),
                "CLIENT"
        );
    }
}
