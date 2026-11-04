package com.ds.device.service;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

@Component
public class OwnerLookup {
    private final RestClient users;

    public OwnerLookup(@Value("${USER_SERVICE_URL:http://localhost:8080}") String baseUrl) {
        HttpClient http = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(3))
                .build();
        JdkClientHttpRequestFactory factory = new JdkClientHttpRequestFactory(http);
        factory.setReadTimeout(Duration.ofSeconds(5));
        users = RestClient.builder().baseUrl(baseUrl).requestFactory(factory).build();
    }

    public void requireExisting(UUID userId, String token) {
        if (userId == null) {
            return;
        }

        try {
            users.get().uri("/users/{id}", userId)
                    .headers(headers -> headers.setBearerAuth(token))
                    .retrieve().toBodilessEntity();
        } catch (HttpClientErrorException.NotFound ex) {
            throw new ResponseStatusException(HttpStatus.valueOf(422), "Unknown device owner", ex);
        } catch (RestClientException ex) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Cannot verify device owner", ex);
        }
    }
}
