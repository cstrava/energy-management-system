
package com.ds.auth.client;

import com.ds.auth.security.JwtService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.util.UUID;

@Component
public class UserServiceClient {

    private final RestClient restClient;
    private final JwtService jwtService;

    public UserServiceClient(
            @Value("${app.user-service.url}") String userServiceUrl,
            JwtService jwtService) {

        this.restClient = RestClient.builder()
                .baseUrl(userServiceUrl)
                .build();

        this.jwtService = jwtService;
    }

    public void createClientProfile(
            UUID userId,
            String username,
            String name) {

        String token = jwtService.generateServiceToken();

        ProfileRequest request =
                new ProfileRequest(userId, username, name);

        restClient.post()
                .uri("/users/internal/profiles")
                .header(
                        HttpHeaders.AUTHORIZATION,
                        "Bearer " + token
                )
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .toBodilessEntity();
    }

    public void updateClientProfile(
            UUID userId,
            String username,
            String name) {

        String token = jwtService.generateServiceToken();

        ProfileUpdateRequest request =
                new ProfileUpdateRequest(username, name);

        restClient.put()
                .uri("/users/internal/profiles/{id}", userId)
                .header(
                        HttpHeaders.AUTHORIZATION,
                        "Bearer " + token
                )
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .toBodilessEntity();
    }

    private record ProfileRequest(
            UUID userId,
            String username,
            String name
    ) {
    }

    private record ProfileUpdateRequest(
            String username,
            String name
    ) {
    }

    public void deleteClientProfile(UUID userId) {

        String token = jwtService.generateServiceToken(
                "user-service"
        );

        restClient.delete()
                .uri("/users/internal/profiles/{id}", userId)
                .header(
                        HttpHeaders.AUTHORIZATION,
                        "Bearer " + token
                )
                .retrieve()
                .toBodilessEntity();
    }

}
