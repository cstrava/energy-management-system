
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
import com.ds.auth.dto.UpdateUserRequestDTO;
import com.ds.auth.client.DeviceServiceClient;

@Service
public class AuthService {


    private final CredentialRepository credentialRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final UserServiceClient userServiceClient;
    private final DeviceServiceClient deviceServiceClient;

    public AuthService(
            CredentialRepository credentialRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService,
            UserServiceClient userServiceClient,
            DeviceServiceClient deviceServiceClient) {

        this.credentialRepository = credentialRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
        this.userServiceClient = userServiceClient;
        this.deviceServiceClient = deviceServiceClient;
    }

    public LoginResponseDTO login(LoginRequestDTO request) {

        Credential credential = credentialRepository
                .findByUsername(request.username())
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.UNAUTHORIZED,
                        "Invalid username or password"
                ));

        if (credential.isPendingDelete()) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Account is pending deletion"
            );
        }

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

    public RegisterResponseDTO createUserByAdmin(
            RegisterRequestDTO request,
            String adminUserId) {

        UUID adminId;

        try {
            adminId = UUID.fromString(adminUserId);
        } catch (IllegalArgumentException ex) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Invalid administrator identity"
            );
        }

        Credential admin = credentialRepository
                .findByUserId(adminId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.FORBIDDEN,
                        "Administrator account not found"
                ));

        if (!"ADMIN".equals(admin.getRole())) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Administrator privileges required"
            );
        }

        return register(request);
    }


    public RegisterResponseDTO updateUserByAdmin(
            UUID userId,
            UpdateUserRequestDTO request,
            String adminUserId) {

        UUID adminId;

        try {
            adminId = UUID.fromString(adminUserId);
        } catch (IllegalArgumentException ex) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Invalid administrator identity"
            );
        }

        Credential admin = credentialRepository
                .findByUserId(adminId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.FORBIDDEN,
                        "Administrator not found"
                ));

        if (!"ADMIN".equals(admin.getRole())) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Administrator privileges required"
            );
        }

        Credential credential = credentialRepository
                .findByUserId(userId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND,
                        "User not found"
                ));

        if (credential.isPendingDelete()) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT,
                    "Account is pending deletion"
            );
        }

        if (!"CLIENT".equals(credential.getRole())) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Only CLIENT accounts can be edited"
            );
        }

        String oldUsername = credential.getUsername();
        String newUsername = request.username().trim();

        if (!oldUsername.equals(newUsername)
                && credentialRepository.existsByUsername(newUsername)) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT,
                    "Username already exists"
            );
        }

        credential.setUsername(newUsername);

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
            userServiceClient.updateClientProfile(
                    userId,
                    newUsername,
                    request.name().trim()
            );
        } catch (RestClientException ex) {

            credential.setUsername(oldUsername);
            credentialRepository.saveAndFlush(credential);

            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY,
                    "Could not update user profile",
                    ex
            );
        }

        return new RegisterResponseDTO(
                userId,
                newUsername,
                request.name().trim(),
                credential.getRole()
        );
    }


    public void deleteUserByAdmin(
            UUID userId,
            String adminUserId) {

        UUID adminId;

        try {
            adminId = UUID.fromString(adminUserId);
        } catch (IllegalArgumentException ex) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Invalid administrator identity"
            );
        }

        Credential admin = credentialRepository
                .findByUserId(adminId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.FORBIDDEN,
                        "Administrator not found"
                ));

        if (!"ADMIN".equals(admin.getRole())
                || admin.isPendingDelete()) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Administrator privileges required"
            );
        }

        Credential credential = credentialRepository
                .findByUserId(userId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND,
                        "User not found"
                ));

        if (!"CLIENT".equals(credential.getRole())) {
            throw new ResponseStatusException(
                    HttpStatus.FORBIDDEN,
                    "Only CLIENT accounts can be deleted"
            );
        }

        if (!credential.isPendingDelete()) {
            credential.setPendingDelete(true);
            credentialRepository.saveAndFlush(credential);
        }

        try {
            deviceServiceClient.unassignUserDevices(userId);

            userServiceClient.deleteClientProfile(userId);

            credentialRepository.deleteById(credential.getId());

        } catch (RestClientException ex) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_GATEWAY,
                    "Deletion incomplete. Retry the operation.",
                    ex
            );
        }
    }

}
