// Import Angular's dependency injection decorator
import { Injectable } from '@angular/core';

// Import Angular's HTTP client
import { HttpClient } from '@angular/common/http';
import { API_URL } from '../api';
import { AuthService } from './auth.service';

// Import Observable for handling asynchronous API requests
import { Observable } from 'rxjs';


// Service for handling all habit-related API requests
@Injectable({
  providedIn: 'root',
})
export class HabitService {

  // Base URL for all habit endpoints
  private readonly apiUrl = API_URL;

  constructor(private http: HttpClient, private authService: AuthService) {}

  // Retrieve all active habits for the logged-in user
  getHabits(): Observable<any> {
    return this.http.get(
      `${this.apiUrl}/habits/`,
      this.authService.getAuthHeaders()
    );
  }

  // Create a new habit
  addHabit(habit: any): Observable<any> {
    return this.http.post(
      `${this.apiUrl}/habits/`,
      habit,
      this.authService.getAuthHeaders()
    );
  }

  // Update a habit's completion status
  completeHabit(id: number, completed: boolean): Observable<any> {
    return this.http.post(
      `${this.apiUrl}/habits/${id}/complete/`,
      {
        completed: completed
      },
      this.authService.getAuthHeaders()
    );
  }

  // Update a habit's title and/or description
  updateHabit(id: number, habit: any): Observable<any> {
    return this.http.put(
      `${this.apiUrl}/habits/${id}/update/`,
      habit,
      this.authService.getAuthHeaders()
    );
  }

  // Soft delete a habit
  deleteHabit(id: number): Observable<any> {
    return this.http.delete(
      `${this.apiUrl}/habits/${id}/delete/`,
      this.authService.getAuthHeaders()
    );
  }
}