// Import Angular's dependency injection decorator
import { Injectable } from '@angular/core';

// Import Angular's HTTP client for making API requests
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { API_URL } from '../api';


// Service responsible for handling user authentication
@Injectable({
  providedIn: 'root',
})
export class AuthService {

  // Base URL for the authentication API
  private readonly apiUrl = API_URL;

  // Inject Angular's HTTP client
  constructor(private http: HttpClient) {}

  // Send a registration request to create a new user account
  register(userData: any) {
    return this.http.post(
      `${this.apiUrl}/register/`,
      userData
    );
  }

  // Send login credentials and receive an authentication token
  login(credentials: any) {
    return this.http.post<{ token: string }>(
      `${this.apiUrl}/login/`,
      credentials
    );
  }

  // Get the saved authentication token
  getToken() {
    return localStorage.getItem('token');
  }

  setToken(token: string) {
    localStorage.setItem('token', token);
  }

  // Remove the saved authentication token
  logout() {
    localStorage.removeItem('token');
  }

  // Create authorization headers using the saved token
  getAuthHeaders() {
    const token = this.getToken();

    return {
      headers: token ? new HttpHeaders({ Authorization: `Token ${token}` }) : new HttpHeaders()
    };
  }

  // Retrieve the logged-in user's profile
  getProfile() {
    return this.http.get(
      `${this.apiUrl}/profile/`,
      this.getAuthHeaders()
    );
  }

  // Update the logged-in user's profile
  updateProfile(profileData: any) {
    return this.http.put(
      `${this.apiUrl}/profile/`,
      profileData,
      this.getAuthHeaders()
    );
  }
}
