
package com.ds.auth.controller;

import com.ds.auth.dto.LoginRequestDTO;
import com.ds.auth.dto.LoginResponseDTO;
import com.ds.auth.dto.RegisterRequestDTO;
import com.ds.auth.dto.RegisterResponseDTO;
import com.ds.auth.service.AuthService;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;

import jakarta.validation.Valid;

import org.springframework.http.HttpStatus;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import com.ds.auth.dto.UpdateUserRequestDTO;
import java.util.UUID;

import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;

@RestController
@RequestMapping("/auth")
public class AuthController {

    private final AuthService authService;

    public AuthController(AuthService authService) {
        this.authService = authService;
    }

    @PostMapping("/login")
    @Operation(summary = "Sign in with a username and password to receive a bearer token.")
    @ApiResponse(responseCode = "200", description = "Bearer token and account details returned.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Invalid credentials.", content = {})
    @ApiResponse(responseCode = "403", description = "Account pending deletion.", content = {})
    public ResponseEntity<LoginResponseDTO> login(
            @Valid @RequestBody LoginRequestDTO request) {

        return ResponseEntity.ok(authService.login(request));
    }

    @PostMapping("/register")
    @Operation(summary = "Register a client account and create its user profile.")
    @ApiResponse(responseCode = "201", description = "Client account created.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "409", description = "Username already exists.", content = {})
    @ApiResponse(responseCode = "502", description = "A dependent service call failed.", content = {})
    public ResponseEntity<RegisterResponseDTO> register(
            @Valid @RequestBody RegisterRequestDTO request) {

        RegisterResponseDTO response = authService.register(request);

        return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(response);
    }

    @SecurityRequirement(name = "bearerAuth")
    @PutMapping("/admin/users/{id}")
    @Operation(summary = "Update the username and display name of a client account.")
    @ApiResponse(responseCode = "200", description = "Updated client account returned.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @ApiResponse(responseCode = "404", description = "Requested resource does not exist.", content = {})
    @ApiResponse(responseCode = "409", description = "Username already exists or account update conflicts with its current state.", content = {})
    @ApiResponse(responseCode = "502", description = "A dependent service call failed.", content = {})
    public ResponseEntity<RegisterResponseDTO> updateUserByAdmin(
            @Parameter(description = "Client account ID") @PathVariable UUID id,
            @Valid @RequestBody UpdateUserRequestDTO request,
            @AuthenticationPrincipal Jwt jwt) {

        RegisterResponseDTO response =
                authService.updateUserByAdmin(
                        id,
                        request,
                        jwt.getSubject()
                );

        return ResponseEntity.ok(response);
    }

    @SecurityRequirement(name = "bearerAuth")
    @DeleteMapping("/admin/users/{id}")
    @Operation(summary = "Delete a client account and unassign its devices.")
    @ApiResponse(responseCode = "204", description = "Deletion completed.", content = {})
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @ApiResponse(responseCode = "404", description = "Requested resource does not exist.", content = {})
    @ApiResponse(responseCode = "502", description = "A dependent service call failed.", content = {})
    public ResponseEntity<Void> deleteUserByAdmin(
            @Parameter(description = "Client account ID") @PathVariable UUID id,
            @AuthenticationPrincipal Jwt jwt) {

        authService.deleteUserByAdmin(
                id,
                jwt.getSubject()
        );

        return ResponseEntity.noContent().build();
    }

    @SecurityRequirement(name = "bearerAuth")
    @PostMapping("/admin/users")
    @Operation(summary = "Create a client account as an administrator.")
    @ApiResponse(responseCode = "201", description = "Client account created.", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid request body or parameter.", content = {})
    @ApiResponse(responseCode = "401", description = "Missing, invalid or expired access token.", content = {})
    @ApiResponse(responseCode = "403", description = "Insufficient permission for this operation.", content = {})
    @ApiResponse(responseCode = "409", description = "Username already exists.", content = {})
    @ApiResponse(responseCode = "502", description = "A dependent service call failed.", content = {})
    public ResponseEntity<RegisterResponseDTO> createUserByAdmin(
            @Valid @RequestBody RegisterRequestDTO request,
            @AuthenticationPrincipal Jwt jwt) {

        RegisterResponseDTO response =
                authService.createUserByAdmin(
                        request,
                        jwt.getSubject()
                );

        return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(response);
    }
}
