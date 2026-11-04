
package com.ds.auth.client;

import com.ds.auth.security.JwtService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.util.UUID;

@Component
public class DeviceServiceClient {

    private final RestClient restClient;
    private final JwtService jwtService;

    public DeviceServiceClient(
            @Value("${app.device-service.url}") String deviceServiceUrl,
            JwtService jwtService) {

        this.restClient = RestClient.builder()
                .baseUrl(deviceServiceUrl)
                .build();

        this.jwtService = jwtService;
    }

    public void unassignUserDevices(UUID userId) {

        String token = jwtService.generateServiceToken(
                "device-service"
        );

        restClient.put()
                .uri("/devices/internal/unassign/{userId}", userId)
                .header(
                        HttpHeaders.AUTHORIZATION,
                        "Bearer " + token
                )
                .retrieve()
                .toBodilessEntity();
    }
}
