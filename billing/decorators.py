from . models import *
from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect

def logged_inn2(function):
    def _function(request,*args,**kwargs):
        m = Registration.objects.get(user = request.user)
        if m.User_role != 'admin':
            try:
                del request.session['logg']
                messages.success(request, 'Please login as admin')
                return HttpResponseRedirect('home')
            except:
                messages.success(request, 'Please login as admin')
                return HttpResponseRedirect('home')
        else:
            return function(request, *args, **kwargs)
    return _function

def logged_inn4(function):
    def _function(request,*args,**kwargs):
        m = Registration.objects.get(user = request.user)
        if m.User_role != 'employee':
            try:
                del request.session['logg']
                messages.success(request, 'Please login as Employee')
                return HttpResponseRedirect('home')
            except:
                messages.success(request, 'Please login as Employee')
                return HttpResponseRedirect('home')
        else:
            return function(request, *args, **kwargs)
    return _function

def logged_in_staff(function):
    def _function(request, *args, **kwargs):
        try:
            m = Registration.objects.get(user=request.user)
            if m.User_role != 'staff':
                try:
                    del request.session['logg']
                except KeyError:
                    pass
                messages.warning(request, 'Please login as Staff')
                return redirect('home')
        except Registration.DoesNotExist:
            messages.warning(request, 'Please login as Staff')
            return redirect('home')
        return function(request, *args, **kwargs)
    return _function



def logged_in_supplier(function):
    def _function(request, *args, **kwargs):
        try:
            m = Registration.objects.get(user=request.user)
            if m.User_role != 'supplier':
                request.session.pop('logg', None)
                messages.warning(request, 'Please login as supplier')
                return redirect('home')
        except Registration.DoesNotExist:
            messages.warning(request, 'Please login as supplier')
            return redirect('home')

        return function(request, *args, **kwargs)
    return _function
