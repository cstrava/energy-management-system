
package com.ds.auth.service;

import com.ds.auth.dto.LoginRequestDTO;
import com.ds.auth.dto.LoginResponseDTO;
import com.ds.auth.entity.Credential;
import com.ds.auth.repository.CredentialRepository;
import com.ds.auth.security.JwtService;

import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class AuthService {

    private final CredentialRepository credentialRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthService(
            CredentialRepository credentialRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService) {

        this.credentialRepository = credentialRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    public LoginResponseDTO login(LoginRequestDTO request) {

        Credential credential = credentialRepository
                .findByUsername(request.username())
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.UNAUTHORIZED,
                        "Invalid username or password"
                ));

        System.out.println("Credential found: " + credential.getUsername());

        if (!passwordEncoder.matches(
                request.password(),
                credential.getPasswordHash())) {

            System.out.println("Password verification FAILED");

            throw new ResponseStatusException(
                    HttpStatus.UNAUTHORIZED,
                    "Invalid username or password"
            );
        }

        System.out.println("Password verification PASSED");

        String token = jwtService.generateToken(credential);

        return new LoginResponseDTO(
                token,
                "Bearer",
                credential.getUserId(),
                credential.getUsername(),
                credential.getRole()
        );
    }

}
